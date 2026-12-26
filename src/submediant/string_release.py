"""Isolated string contact and release diagnostics."""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class BridgeResponse:
    force_n: np.ndarray
    velocity_m_s: np.ndarray
    rate_hz: int

    def __post_init__(self):
        require(self.rate_hz > 0 and isfinite(self.rate_hz)
                and self.force_n.shape == self.velocity_m_s.shape
                and self.force_n.ndim == 1 and self.force_n.size
                and np.isfinite(self.force_n).all() and np.isfinite(self.velocity_m_s).all(),
                'Expected aligned finite bridge observations')

    @property
    def impulse_ns(self):
        return float(self.force_n.sum()/self.rate_hz)

    @property
    def centroid_hz(self):
        v = self.velocity_m_s
        weights = abs(np.fft.rfft(v))**2
        require(weights.sum() > 0, 'Silent bridge')
        return float(np.average(np.fft.rfftfreq(v.size, 1/self.rate_hz), weights=weights))


@dataclass(frozen=True)
class BridgeMode:
    mass_kg: float
    frequency_hz: float
    decay_s_inv: float

    def __post_init__(self):
        require(all(isfinite(q) for q in (self.mass_kg, self.frequency_hz, self.decay_s_inv))
                and self.mass_kg > 0 and 0 <= self.decay_s_inv < 2*np.pi*self.frequency_hz,
                'Expected underdamped bridge')


@dataclass(frozen=True)
class ForcePulse:
    start: int
    length: int
    impulse_ns: float

    def __post_init__(self):
        require(isinstance(self.start, int) and self.start >= 0
                and isinstance(self.length, int) and self.length > 0
                and isfinite(self.impulse_ns), 'Invalid pulse')


class BridgeAttack:
    """Impulse-invariant propagation with prescribed, independently timed contacts."""

    def trace(self, mode: BridgeMode, rate_hz: int, pull_n, pulses: tuple[ForcePulse, ...]):
        force = np.array(pull_n, dtype=float, copy=True)
        require(force.ndim == 1 and isfinite(rate_hz) and rate_hz > 2*mode.frequency_hz,
                'Invalid bridge sampling')
        for pulse in pulses:
            end = pulse.start+pulse.length
            require(end <= force.size, 'Pulse exceeds observation')
            force[pulse.start:end] += pulse.impulse_ns*rate_hz/pulse.length
        loss = mode.decay_s_inv
        w = np.sqrt((2*np.pi*mode.frequency_hz)**2-loss**2)
        rotation = np.exp(complex(-loss, w)/rate_hz)
        state = 0j  # real = velocity + loss * displacement, imaginary = w * displacement
        velocity = np.empty_like(force)
        for i, f in enumerate(force):
            state = state*rotation + f/(mode.mass_kg*rate_hz)
            velocity[i] = state.real - loss/w*state.imag
        return BridgeResponse(force, velocity, rate_hz)


@dataclass(frozen=True)
class PluckObservation:
    position: float
    amplitudes: tuple[float, ...]

    def __post_init__(self):
        require(0 < self.position < 1 and len(self.amplitudes)
                and np.isfinite(self.amplitudes).all(), 'Invalid pluck geometry')


class CourseTransfer:
    """Estimate modal envelopes across signed plucks with uncertain nodes (PMS)."""

    def recover(self, observations: tuple[PluckObservation, ...], floor: float):
        require(len(observations) and 0 < floor < 1, 'Missing geometry or mask')
        n = np.arange(1, 1+len(observations[0].amplitudes))
        projection = np.array([np.sin(n*np.pi*x.position) for x in observations])
        projection[abs(projection) < floor] = 0
        normal = (projection**2).sum(axis=0)
        require((normal > 0).all(), 'Unobserved modes')
        return (projection*np.array([x.amplitudes for x in observations])).sum(axis=0)/normal

    def transfer(self, weights, position, open_hz, semitones, touch, damping_s_inv, duration_s):
        require(0 < position < 1 and 0 < touch < 1 and open_hz > 0
                and damping_s_inv >= 0 and duration_s >= 0
                and np.isfinite([open_hz, semitones, damping_s_inv, duration_s]).all()
                and np.ndim(weights) == 1 and len(weights) and np.isfinite(weights).all(),
                'Invalid course')
        modes = np.arange(1, len(weights)+1)
        gain = np.exp(-damping_s_inv*duration_s*np.sin(np.pi*modes*touch)**2)
        return modes*open_hz*2**(semitones/12), weights*np.sin(np.pi*modes*position)*gain


class StringJunction:
    """Normalized two-terminal contact and propagation geometry inspired by Faust."""

    def reaction(self, first, second, stiffness, scale, damping):
        gap = np.asarray(first, float)-np.asarray(second, float)
        require(gap.ndim == 1 and gap.size and np.shape(first) == np.shape(second)
                and np.isfinite(gap).all() and stiffness > 0 and scale > 0 and damping >= 0
                and np.isfinite([stiffness, scale, damping]).all(), 'Invalid pick')
        # Slope changes sign one tenth of the way to full release.
        elastic = -.1*stiffness*np.sign(gap)*np.minimum(9*abs(gap), scale-abs(gap))
        force = np.where(abs(gap) < scale, elastic+damping*np.diff(gap, prepend=0.), 0.)
        return -force, force

    def return_delays(self, transit_samples, position):
        require(0 < position < 1 and isfinite(transit_samples) and transit_samples > 0,
                'Invalid wave path')
        near = 2*transit_samples*position
        return near, 2*transit_samples-near


@dataclass(frozen=True)
class LossCommands:
    decay_s: tuple[float, float]
    high_loss: np.ndarray


class CrownRelease:
    """GuitarPhys release-limited regime before loop coefficient smoothing."""

    def commands(self, rate_hz, initial_pitch, pitches, speed):
        require(0 <= speed <= 1 and isfinite(rate_hz) and rate_hz > 0
                and isfinite(initial_pitch) and np.ndim(pitches) == 1 and len(pitches)
                and np.isfinite(pitches).all(), 'Invalid slide')
        duration = min(96, max(12, int(rate_hz*.0014)))
        crossings = np.diff(np.floor(np.r_[initial_pitch, pitches]+.5)) != 0
        index = np.arange(len(pitches))
        last = np.maximum.accumulate(np.where(crossings, index, -duration))
        loss = np.array([.38, .40])+.14*max(speed, .05)
        high = loss + (index-last < duration)[:, None]*np.array([.08, .06])
        scale = 1.15-.55*max(speed, .05)
        return LossCommands((.088*scale, .105*scale), high)


class StringReleaseConfig(Config):
    def get_bridge_attack_class(self): return BridgeAttack
    def get_course_transfer_class(self): return CourseTransfer
    def get_string_junction_class(self): return StringJunction
    def get_crown_release_class(self): return CrownRelease

    def configure(self):
        super().configure()
        self.register(BridgeAttack, self.get_bridge_attack_class(), singleton=True)
        self.register(CourseTransfer, self.get_course_transfer_class(), singleton=True)
        self.register(StringJunction, self.get_string_junction_class(), singleton=True)
        self.register(CrownRelease, self.get_crown_release_class(), singleton=True)
