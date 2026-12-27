"""Discrete flute loops for offline comparisons.

See luthier2-flute-loop for flute-lv2, Brochec and mariusono attribution.
"""
from dataclasses import dataclass
from math import atan2, cos, isfinite, sin, tau

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import integer, require


class LoopClock:
    """First phase closure of two interpolated half paths with one feedback tap."""

    def period(self, nominal: float, compensate: bool, pole: float | None, jet: int):
        integer(jet, 0, 1000000, 'jet lag')
        require(4 < nominal < 1e6 and (pole is None or 0 <= pole < 1),
                'Invalid delay or blocking pole')
        half = nominal/2
        fraction = half%1
        fixed = 2*int(half)+1-int(compensate)+jet

        def closure(angle):
            interpolation = atan2(fraction*sin(angle), 1-fraction+fraction*cos(angle))
            phase = fixed*angle+2*interpolation
            if pole is not None:
                phase -= atan2(sin(angle), 1-cos(angle))-atan2(
                    pole*sin(angle), 1-pole*cos(angle))
            return phase-tau

        return tau/brentq(closure, 1e-12, tau*.49, xtol=1e-15)


@dataclass(frozen=True)
class Reflection:
    """Two coincident direct taps and a first-order reflected branch."""
    bore_frames: int
    jet_frames: int
    voice: float
    feedback: float = .98
    local: float = .99
    reflection: float = .897
    tap: float = .3333
    direct: float = .333

    def __post_init__(self):
        integer(self.bore_frames, 1, 1000000, 'tube length')
        integer(self.jet_frames, 1, 1000000, 'jet length')
        require(all(isfinite(x) for x in vars(self).values()), 'Invalid return weights')


class ReflectedJet:
    """Cubic jet, complementary filter and damped outward and return paths."""

    def render(self, loop: Reflection, drive):
        output = self.finite_prefix(loop, drive)
        require(len(output) == len(drive), 'Unstable reflected jet')
        return output

    @np.errstate(over='ignore', invalid='ignore')
    def finite_prefix(self, loop: Reflection, drive):
        """Stop at the first nonfinite output. Its zero-based index is the prefix length.

        The bore can still emit delayed finite samples after internal overflow.
        A full prefix only establishes finite output for the supplied duration.
        """
        x = np.asarray(drive, float)
        require(x.ndim == 1 and x.size and np.isfinite(x).all(), 'Expected finite drive')
        jet, bore, echoes, out = np.zeros((4, x.size))
        local = wall = reflection = 0.
        for t, sample in enumerate(x):
            # The reference bypasses each outgoing delay through its first
            # full length, and silences the returning path until it fills.
            back = loop.feedback*echoes[t-1-loop.bore_frames] if t > loop.bore_frames+1 else 0.
            jet[t] = sample+loop.voice*(loop.local*local+back)
            v = jet[t-loop.jet_frames] if t > loop.jet_frames else jet[t]
            source = v-v**3
            local = .5*(source-local)
            wall = .5*(wall+source-local+back)
            bore[t] = wall
            wave = bore[t-loop.bore_frames] if t > loop.bore_frames else wall
            tap = wave*loop.tap
            reflection = .5*loop.reflection*(tap+reflection)
            echoes[t] = 2*tap+reflection
            out[t] = wave*loop.direct+2*tap
            if not isfinite(out[t]):
                return out[:t].copy()
        return out


@dataclass(frozen=True)
class SplitReturn:
    """Pressure returns before the jet delay and after the cubic transfer."""
    inlet: float
    bypass: float
    cutoff_hz: float
    quality: float
    blocker: float

    def __post_init__(self):
        require(all(isfinite(x) for x in vars(self).values()) and self.quality > 0
                and self.cutoff_hz > 0 and 0 <= self.blocker < 1, 'Invalid split return')


class SplitJet:
    def render(self, loop: SplitReturn, drive, period, level, rate: int):
        """Read whole-frame bore and half-period jet taps on independent clocks."""
        integer(rate, 1, 768000, 'sample rate')
        controls = np.asarray([drive, period, level], float)
        require(controls.ndim == 2 and controls.size and np.isfinite(controls).all()
                and (controls[1] >= 2).all() and loop.cutoff_hz < rate/2,
                'Invalid split return controls')
        omega = tau*loop.cutoff_hz/rate
        alpha = sin(omega)/(2*loop.quality)
        gain = (1-cos(omega))/(2*(1+alpha))
        first, second = 2*cos(omega)/(1+alpha), (alpha-1)/(1+alpha)
        air, velocity, output = np.zeros_like(controls)
        memory = delayed = feedback = dc = 0.
        for t, (x, length, amplitude) in enumerate(controls.T):
            air[t] = x+loop.inlet*feedback
            lag = int(length/2)
            v = air[t-lag] if t >= lag else 0.
            force = v*(1-v*v)+loop.bypass*feedback
            # Transposed second-order section with a double zero at Nyquist.
            y = gain*force+memory
            memory, delayed = 2*gain*force+first*y+delayed, gain*force+second*y
            velocity[t] = y
            feedback = velocity[t-int(length)] if t >= int(length) else 0.
            current = amplitude*y
            output[t] = current+dc
            dc = loop.blocker*output[t]-current
            require(isfinite(output[t]), 'Unstable split jet')
        return output


class FluteLoopConfig(Config):
    def get_loop_clock_class(self): return LoopClock
    def get_reflected_jet_class(self): return ReflectedJet
    def get_split_jet_class(self): return SplitJet

    def configure(self):
        super().configure()
        self.register(LoopClock, self.get_loop_clock_class(), singleton=True)
        self.register(ReflectedJet, self.get_reflected_jet_class(), singleton=True)
        self.register(SplitJet, self.get_split_jet_class(), singleton=True)
