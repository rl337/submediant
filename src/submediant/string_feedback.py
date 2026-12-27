"""Offline reciprocal supports and normalized nonlinear feedback.

PMS world strings and GutterSynth motivate these controls. See the
string feedback study for pinned sources and the isolated update scope.
"""
from dataclasses import dataclass
from math import isfinite, pi, sqrt, tan, tau

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class SupportMode:
    mass_kg: float
    frequency_hz: float
    decay_per_s: float

    def __post_init__(self):
        require(0 < self.mass_kg < np.inf and 0 < self.frequency_hz < np.inf
                and 0 <= self.decay_per_s < np.inf, 'Invalid support mode')

    @classmethod
    def circular(cls, radius_m, surface_kg_m2, tension_n_m, mass_kg, decay_per_s):
        require(all(0 < v < np.inf for v in (radius_m, surface_kg_m2, tension_n_m)),
                'Invalid circular membrane')
        return cls(mass_kg, 2.404825557695773*sqrt(tension_n_m/surface_kg_m2)/(tau*radius_m),
                   decay_per_s)


@dataclass(frozen=True)
class LoadedTrace:
    donor_m: np.ndarray
    final_speed_m_s: float
    positive_return_j: float


class GrazingSupport:
    """A spring to ground or a mobile support, and a separate one-sided contact."""

    def ring(self, donor: SupportMode, receiver: SupportMode | None, coupling_n_m: float,
             contact_n_m: float, gap_m: float, speed_m_s: float, rate_hz: float,
             frames: int) -> LoadedTrace:
        integer(frames, 1, 10_000_000, 'ring length')
        require(all(0 <= v < np.inf for v in (gap_m, coupling_n_m, contact_n_m))
                and isfinite(speed_m_s) and 0 < rate_hz < np.inf, 'Invalid launch or coupling')
        w2 = (tau*donor.frequency_hz)**2
        u2 = (tau*receiver.frequency_hz)**2 if receiver else 0.
        scale = coupling_n_m/receiver.mass_kg if receiver else 0.
        damping = 2*receiver.decay_per_s if receiver else 0.
        require(w2+(coupling_n_m+contact_n_m)/donor.mass_kg+u2+scale < rate_hz**2,
                'Underresolved coupled motion')

        def flow(state):
            x, v, y, u, _ = state
            bridge = coupling_n_m*(y-x)-contact_n_m*max(0., x-gap_m)
            return np.array([v, bridge/donor.mass_kg-w2*x-2*donor.decay_per_s*v,
                             u, scale*(x-y)-u2*y-damping*u, max(0., coupling_n_m*y*v)])

        h = 1/rate_hz
        state = np.array([0., speed_m_s, 0., 0., 0.])
        trace = np.empty(frames)
        for index in range(frames):
            a = flow(state)
            b = flow(state+.5*h*a)
            c = flow(state+.5*h*b)
            d = flow(state+h*c)
            state += h/6*(a+2*b+2*c+d)
            trace[index] = state[0]
        require(np.isfinite(trace).all() and np.isfinite(state).all(), 'Unstable support')
        return LoadedTrace(trace, state[1], state[4])


class CubicFeedback:
    """Single bilinear band with a clipped, discrete cubic oscillator return."""

    def response(self, drive, center_hz: float, rate_hz: float, quality: float,
                 gain: float, damping: float, smoothing: float):
        require(0 < center_hz < rate_hz/2 < np.inf and 0 < quality < np.inf
                and 0 <= gain < np.inf and 0 <= damping < np.inf and 1 <= smoothing < np.inf,
                'Invalid band or return')
        drive = np.asarray(drive, dtype=float)
        require(drive.ndim == 1 and drive.size and np.isfinite(drive).all(), 'Invalid drive')
        k = tan(pi*center_hz/rate_hz)
        norm = 1/(1+k/quality+k*k)
        a, b, c = k/quality*norm, 2*(k*k-1)*norm, (1-k/quality+k*k)*norm
        state = velocity = z1 = z2 = 0.
        trace = np.empty((drive.size, 2))
        for index, force in enumerate(drive):
            # Transposed second order section, sampled before moving the oscillator.
            band = a*state+z1
            z1, z2 = z2-b*band, -a*state-c*band
            signal = gain*band
            velocity = (1-damping)*velocity+signal*(1-signal*signal)+force
            trial = (signal-state+velocity)/smoothing
            require(isfinite(trial), 'Non-finite cubic return')
            state = float(np.float32(max(-1., min(1., trial))))
            trace[index] = state, signal/8
        return trace


class DoubleWell:
    """Continuous normalized oscillator with a first-order filtered position."""

    def settle(self, forces, gain: float, bandwidth: float, damping: float,
               duration: float, step: float):
        require(0 <= gain < np.inf and 0 < bandwidth < np.inf and 0 < damping < np.inf
                and 0 < step <= duration < np.inf, 'Invalid return or clock')
        count = round(duration/step)
        require(abs(count*step-duration) < 1e-10 and len(forces) and np.isfinite(forces).all(),
                'Expected finite levels and integral dwell')
        x, v, z = -1., 0., -1.
        trace = []
        peak = 1.
        half = step/2
        for level in forces:
            drive = float(level)

            def flow(q, speed, filtered):
                return (speed, q*(1-q*q)-damping*speed+drive+gain*filtered, bandwidth*(q-filtered))

            for _ in range(count):
                a, b, c = flow(x, v, z)
                d, e, f = flow(x+half*a, v+half*b, z+half*c)
                g, h, i = flow(x+half*d, v+half*e, z+half*f)
                j, k, m = flow(x+step*g, v+step*h, z+step*i)
                x += step/6*(a+2*(d+g)+j)
                v += step/6*(b+2*(e+h)+k)
                z += step/6*(c+2*(f+i)+m)
                peak = max(peak, abs(x))
            require(all(map(isfinite, (x, v, z))), 'Unstable feedback path')
            trace.append((x, z))
        return np.array(trace), peak


class StringFeedbackConfig(Config):
    def get_grazing_support_class(self): return GrazingSupport
    def get_cubic_feedback_class(self): return CubicFeedback
    def get_double_well_class(self): return DoubleWell

    def configure(self):
        super().configure()
        self.register(GrazingSupport, self.get_grazing_support_class(), singleton=True)
        self.register(CubicFeedback, self.get_cubic_feedback_class(), singleton=True)
        self.register(DoubleWell, self.get_double_well_class(), singleton=True)
