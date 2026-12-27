"""Opt-in bowed string loops, two-sided stops and a reduced bridge envelope.

The PMS mobility and finger impedance notes motivate the two couplings.
See docs/inspiration/luthier2-cello-motion.md for attribution and limits.
"""
from dataclasses import dataclass
from math import ceil, floor, pi, tau

import numpy as np
from pyiv import Config

from .component_model import require


class MovingTap:
    """Read a fractional sample age before overwriting a circular delay."""

    def read(self, ring: np.ndarray, write: int, delay: float):
        require(1 <= delay <= len(ring), 'Tap age outside available history')
        offset = floor(delay)
        recent = ring[(write-offset) % len(ring)]
        older = ring[(write-offset-1) % len(ring)]
        return recent+(delay-offset)*(older-recent)

    def sample(self, history, source, ages):
        ring = np.array(history, dtype=np.result_type(np.asarray(history), np.asarray(source), float), copy=True)
        require(ring.ndim == 1 and ring.size and len(source) == len(ages)
                and np.isfinite(ring).all() and np.isfinite(source).all(), 'Invalid delay inputs')
        output = np.empty(len(ages), dtype=ring.dtype)
        for tick, age in enumerate(ages):
            output[tick] = self.read(ring, tick, age)
            ring[tick % len(ring)] = source[tick]
        return output


class BowedLoop:
    """Single travelling velocity loop with bounded Coulomb contact."""

    def drive(self, seed_m_s, gain: float, impedance_ns_m: float, friction: float,
              speed_m_s, loads_n):
        state = np.array(seed_m_s, dtype=float, copy=True)
        require(state.ndim == 1 and state.size and np.isfinite(state).all()
                and 0 <= gain <= 1 and 0 < impedance_ns_m < np.inf and 0 <= friction < np.inf
                and len(speed_m_s) == len(loads_n) > 0 and np.isfinite(speed_m_s).all()
                and np.isfinite(loads_n).all() and min(loads_n) >= 0, 'Invalid bow or loop')
        velocity, force = np.empty((2, len(loads_n)))
        resistance = 2*impedance_ns_m
        for tick, (speed, load) in enumerate(zip(speed_m_s, loads_n, strict=True)):
            slot = tick % len(state)
            incoming = gain*state[slot]
            limit = load*friction
            force[tick] = max(-limit, min(limit, resistance*(speed-incoming)))
            state[slot] = velocity[tick] = incoming+force[tick]/resistance
        return velocity, force


@dataclass(frozen=True)
class FingerPad:
    stiffness_n_m: float
    damping_ns_m: float

    def __post_init__(self):
        require(0 <= self.stiffness_n_m < np.inf and 0 <= self.damping_ns_m < np.inf,
                'Invalid finger impedance')


class SplitCourse:
    """Opposite fixed-end returns with an optional Kelvin-Voigt shunt."""

    def __init__(self, tap: MovingTap):
        self.tap = tap

    def scatter(self, initial_m_s, speaking_ticks, total_ticks: int, gain: float,
                impedance_ns_m: float, rate_hz: float, pad: FingerPad | None):
        require(type(total_ticks) is int and total_ticks >= 2 and 0 <= gain <= 1
                and 0 < rate_hz < np.inf and 0 < impedance_ns_m < np.inf
                and len(speaking_ticks) and min(speaking_ticks) >= 1
                and max(speaking_ticks) <= total_ticks-1 and np.isfinite(speaking_ticks).all(),
                'Invalid course lengths or propagation')
        speaking = np.array(initial_m_s, dtype=float, copy=True)
        require(speaking.shape == (total_ticks,) and np.isfinite(speaking).all(),
                'Expected a full initial velocity history')
        after = np.zeros(total_ticks)
        incident, transmitted = np.empty((2, len(speaking_ticks)))
        displacement = 0.
        for tick, delay in enumerate(speaking_ticks):
            a = incident[tick] = -gain*self.tap.read(speaking, tick, delay)
            b = -gain*self.tap.read(after, tick, total_ticks-delay)
            speed = 0.
            if pad is not None:
                # Force balance at the end of the step, including the new spring extension.
                load = 2*impedance_ns_m+pad.damping_ns_m+pad.stiffness_n_m/rate_hz
                speed = (2*impedance_ns_m*(a+b)-pad.stiffness_n_m*displacement)/load
                displacement += speed/rate_hz
            speaking[tick % total_ticks] = speed-a
            after[tick % total_ticks] = transmitted[tick] = speed-b
        return incident, transmitted


class BridgeEnvelope:
    """Near-resonant complex amplitudes under a saturated fundamental bow drive."""

    def trace(self, pitches_hz, bridge_hz: float, quality: float, coupling_s: float,
              gain_s: float, initial: tuple[complex, complex], rate_hz: float, frames: int):
        pitches = np.asarray(pitches_hz, dtype=float)
        require(pitches.ndim == 1 and pitches.size and np.all((0 < pitches) & (pitches < np.inf))
                and type(frames) is int and frames > 0 and len(initial) == 2
                and np.isfinite(initial).all() and 0 <= coupling_s < np.inf
                and all(0 < a < np.inf for a in (bridge_hz, quality, gain_s, rate_hz)),
                'Invalid bridge or oscillator')
        poles = -pi*bridge_hz/quality+1j*tau*(bridge_hz-pitches)
        steps = max(1, ceil(4*(abs(poles).max()+gain_s+coupling_s)/rate_hz))
        dt = 1/(steps*rate_hz)

        def flow(u, v):
            return gain_s*(1-abs(u)**2)*u+1j*coupling_s*v, poles*v+1j*coupling_s*u

        u, v = (np.full(pitches.shape, value, dtype=complex) for value in initial)
        result = np.empty((pitches.size, frames), complex)
        for tick in range(frames):
            result[:, tick] = u
            for _ in range(steps):
                a, b = flow(u, v)
                c, d = flow(u+dt*a/2, v+dt*b/2)
                e, f = flow(u+dt*c/2, v+dt*d/2)
                g, h = flow(u+dt*e, v+dt*f)
                u += dt*(a+2*c+2*e+g)/6
                v += dt*(b+2*d+2*f+h)/6
        return result


class CelloMotionConfig(Config):
    def get_moving_tap_class(self): return MovingTap
    def get_bowed_loop_class(self): return BowedLoop
    def get_split_course_class(self): return SplitCourse
    def get_bridge_envelope_class(self): return BridgeEnvelope

    def configure(self):
        super().configure()
        self.register(MovingTap, self.get_moving_tap_class(), singleton=True)
        self.register(BowedLoop, self.get_bowed_loop_class(), singleton=True)
        self.register(SplitCourse, self.get_split_course_class(), singleton=True)
        self.register(BridgeEnvelope, self.get_bridge_envelope_class(), singleton=True)
