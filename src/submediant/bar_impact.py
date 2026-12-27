"""Offline mallet, bar and resonator observations.

The bar impact report credits Pajupilli, PMS and Balatube and documents
the calibration boundaries of the independent native providers.
"""
from dataclasses import dataclass
from math import pi, tau

import numpy as np
from pyiv import Config
from scipy.linalg import expm
from scipy.signal import lfilter

from .component_model import require


@dataclass(frozen=True)
class ContactForce:
    samples_n: np.ndarray
    separation_s: float


class BarStrike:
    """Linear unilateral tip contact, retaining pre-impact bar velocity."""

    def prescribed(self, frames: int, power: float):
        require(type(frames) is int and frames > 1 and 0 < power < np.inf,
                'Invalid pulse duration or shape')
        return np.sin(np.linspace(0., pi, frames+1))**power

    def contact(self, hz: float, bar_kg: float, tip_kg: float, stiffness_n_m: float,
                bar_m_s: float, tip_m_s: float, rate: int, frames: int, substeps: int) -> ContactForce:
        require(all(type(n) is int and n > 0 for n in (rate, frames, substeps))
                and 0 < hz < rate/2 and all(0 < x < np.inf for x in (bar_kg, tip_kg, stiffness_n_m))
                and -np.inf < bar_m_s < tip_m_s < np.inf, 'Expected a closing strike')
        dt = 1/(rate*substeps)
        w2 = (tau*hz)**2
        require(dt**2*(w2+stiffness_n_m*(1/bar_kg+1/tip_kg)) < 4, 'Unresolved contact')
        x = y = compression = force = 0.
        output = np.zeros(frames)
        for tick in range(1, frames*substeps):
            tip_m_s -= .5*dt*force/tip_kg
            bar_m_s += .5*dt*(force/bar_kg-w2*y)
            x += dt*tip_m_s
            y += dt*bar_m_s
            if x <= y:
                fraction = compression/(compression+y-x)
                return ContactForce(output, dt*(tick-1+fraction))
            compression = x-y
            force = stiffness_n_m*compression
            tip_m_s -= .5*dt*force/tip_kg
            bar_m_s += .5*dt*(force/bar_kg-w2*y)
            if tick % substeps == 0:
                output[tick//substeps] = force
        raise ValueError('No separation in the supplied interval')


class BarMotion:
    """Unit modal velocity envelopes and an ideal equal-mass bar and tube."""

    def axes(self, frequencies_hz, offset, axial, loss_per_s, damper_per_s, pedal, rate, frames):
        hz = np.asarray(frequencies_hz, float)
        require(hz.shape == (3,) and np.all((hz > 0) & (hz < rate/2))
                and 0 <= loss_per_s < np.inf and 0 <= damper_per_s < np.inf
                and abs(offset) <= 1 and abs(axial) <= 1 and type(pedal) is bool
                and type(frames) is int and frames > 0, 'Invalid bar modes or controls')
        loss = loss_per_s + (0. if pedal else damper_per_s)
        poles = np.exp((1j*tau*hz-loss)/rate)
        return np.array([1., offset, axial])[:, None]*(poles[:, None]**np.arange(frames)).real

    def pickup(self, motion, transverse, longitudinal):
        values = np.asarray(motion, float)
        require(values.ndim == 2 and values.shape[0] == 3 and np.isfinite(values).all()
                and np.isfinite([transverse, longitudinal]).all(), 'Invalid modal pickup')
        return np.array([1., transverse, longitudinal]) @ values

    def pair(self, bar_hz, tube_hz, coupling, rate, frames):
        require(0 < max(bar_hz, tube_hz) < rate/2 and min(bar_hz, tube_hz) > 0
                and abs(coupling) < 1 and type(frames) is int and frames > 0,
                'Expected passive bar and tube')
        scale = tau**2*bar_hz*tube_hz*coupling
        generator = np.eye(4, k=2)
        generator[2:, :2] = [[-(tau*bar_hz)**2, scale], [scale, -(tau*tube_hz)**2]]
        step = expm(generator/rate)
        trace = np.empty((2, frames))
        state = np.array([0., 0., 1., 0.])
        for i in range(frames):
            trace[:, i] = state[2:]
            state = step @ state
        return trace


class ImpactBank:
    """Identify observable modal weights given measured drive and known poles."""

    def responses(self, hz, t60_s, drive, rate):
        frequencies, times, signal = (np.asarray(x, float) for x in (hz, t60_s, drive))
        require(frequencies.ndim == 1 and frequencies.shape == times.shape and frequencies.size
                and np.all((frequencies > 0) & (frequencies < rate/2))
                and np.all((times > 0) & np.isfinite(times))
                and signal.ndim == 1 and signal.size and np.isfinite(signal).all(),
                'Invalid modal transfer')
        radii = np.exp(np.log(.001)/(times*rate))
        angles = tau*frequencies/rate
        return np.column_stack([lfilter([1.], [1., -2*r*np.cos(w), r*r], signal)
                                for w, r in zip(angles, radii, strict=True)])

    def fit(self, responses, samples):
        matrix, signal = np.asarray(responses, float), np.asarray(samples, float)
        require(matrix.ndim == 2 and matrix.size and signal.shape == (len(matrix),)
                and np.isfinite(matrix).all() and np.isfinite(signal).all(), 'Invalid observations')
        weights, _, rank, _ = np.linalg.lstsq(matrix, signal, rcond=None)
        require(rank == matrix.shape[1], 'Unresolved modal weights')
        return weights


class BarImpactConfig(Config):
    def get_bar_strike_class(self): return BarStrike
    def get_bar_motion_class(self): return BarMotion
    def get_impact_bank_class(self): return ImpactBank

    def configure(self):
        super().configure()
        self.register(BarStrike, self.get_bar_strike_class(), singleton=True)
        self.register(BarMotion, self.get_bar_motion_class(), singleton=True)
        self.register(ImpactBank, self.get_impact_bank_class(), singleton=True)
