"""Mass-normalized bending with elastic stress and a reduced 2:1 transfer model."""
from dataclasses import dataclass
from math import tau

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class BendingTrace:
    displacement: np.ndarray
    velocity: np.ndarray


class StressModes:
    """Flat plate with quartic potential sum_i (q.T H_i q)^2 / 4."""

    def strike(self, duration_s: float, rate_hz: int, impulse: float) -> np.ndarray:
        """Raised cosine sampled at both endpoints and normalized to total impulse."""
        integer(rate_hz, 1, 768000, 'rate')
        require(0 < duration_s <= 1 and np.isfinite(impulse), 'Invalid impact')
        intervals = round(rate_hz*duration_s)
        require(intervals >= 2, 'Unresolved impact')
        weights = np.hanning(intervals+1)
        return weights*(impulse*rate_hz/weights.sum())

    def advance(self, frequencies_hz, fields, force, rate_hz: int) -> BendingTrace:
        """Advance from rest with staggered half-step velocities, returning post-step motion."""
        integer(rate_hz, 1, 768000, 'rate')
        hz, h, drive = (np.asarray(v, float) for v in (frequencies_hz, fields, force))
        require(hz.ndim == 1 and hz.size and np.all((hz > 0) & (tau*hz < 2*rate_hz))
                and h.ndim == 3 and h.shape[1:] == (hz.size, hz.size)
                and np.isfinite(h).all() and np.array_equal(h, h.transpose(0, 2, 1))
                and drive.ndim == 2 and drive.shape[1] == hz.size and drive.size
                and np.isfinite(drive).all(), 'Invalid frequencies, stress matrices or drive')
        q = np.zeros_like(hz)
        half = np.zeros_like(hz)
        position = np.empty_like(drive)
        velocity = np.empty_like(drive)
        stiffness = (tau*hz)**2
        for i, load in enumerate(drive):
            slopes = h @ q
            acceleration = load-stiffness*q-(slopes @ q) @ slopes
            change = acceleration/rate_hz
            if i:
                velocity[i-1] = half+.5*change
            half += change
            q += half/rate_hz
            position[i] = q
        # The first sample beyond the supplied drive has zero external force.
        slopes = h @ q
        velocity[-1] = half-(stiffness*q+(slopes @ q) @ slopes)/(2*rate_hz)
        require(np.isfinite(position).all() and np.isfinite(velocity).all(), 'Unstable bending modes')
        return BendingTrace(position, velocity)


class HarmonicExchange:
    """Phase-locked energy amplitudes for a fundamental and its second harmonic."""

    def trace(self, initial: float, gain_per_s: float, reciprocal: bool,
              step_s: float, count: int) -> np.ndarray:
        integer(count, 1, 1000000, 'sample count')
        require(type(reciprocal) is bool and 0 < step_s < np.inf and 0 <= gain_per_s < np.inf
                and 0 <= initial < np.inf, 'Invalid exchange parameters')

        def change(state):
            source, upper = state
            return step_s*gain_per_s*np.array([-source*upper if reciprocal else 0., source**2])

        values = np.zeros((count, 2))
        values[0, 0] = initial
        for i in range(1, count):
            state = values[i-1]
            first = change(state)
            second = change(state+first/2)
            third = change(state+second/2)
            fourth = change(state+third)
            values[i] = state+(first+2*(second+third)+fourth)/6
        require(np.isfinite(values).all(), 'Unstable exchange')
        return values


class GongMotionConfig(Config):
    def get_stress_modes_class(self): return StressModes
    def get_harmonic_exchange_class(self): return HarmonicExchange

    def configure(self):
        super().configure()
        self.register(StressModes, self.get_stress_modes_class(), singleton=True)
        self.register(HarmonicExchange, self.get_harmonic_exchange_class(), singleton=True)
