"""Offline rotating-frame loading and split partials for struck resonators.

PMS fan timing, Pajupilli box estimates and Bell Web's paired weights
motivate the probes. See the Luthier2 box response report for scope.
"""
from dataclasses import dataclass
from math import cos, isfinite, pi, sin, sqrt, tau

import numpy as np
from pyiv import Config
from scipy.linalg import expm

from .component_model import integer, require


@dataclass(frozen=True)
class AirChamber:
    volume_m3: float
    mouth_m2: float
    neck_m: float

    def resonance(self, sound_m_s: float, end_radii: float) -> float:
        require(all(0 < x < np.inf for x in (self.volume_m3, self.mouth_m2, sound_m_s))
                and 0 <= self.neck_m < np.inf and 0 <= end_radii < np.inf,
                'Invalid chamber geometry')
        length = self.neck_m+end_radii*sqrt(self.mouth_m2/pi)
        require(length > 0, 'Missing effective neck length')
        return sound_m_s/tau*sqrt(self.mouth_m2/(length*self.volume_m3))


@dataclass(frozen=True)
class ResonatorPair:
    """Positive decay rates and reciprocal exchange, all in inverse seconds."""
    bar_loss: float
    air_loss: float
    exchange: float
    detuning_hz: float = 0.

    def generator(self):
        require(all(0 < v < np.inf for v in (self.bar_loss, self.air_loss))
                and isfinite(self.exchange) and isfinite(self.detuning_hz), 'Invalid resonator')
        return np.array([[-self.bar_loss, -self.exchange],
                         [self.exchange, -self.air_loss+1j*tau*self.detuning_hz]])


class ResonatorResponse:
    """Bar and air motion under stationary or periodically varying coupling."""

    def periodic(self, pair: ResonatorPair, modulation_hz: float, depth: float,
                 order: int, times_s):
        integer(order, 1, 64, 'sideband order')
        times = np.asarray(times_s)
        require(0 < modulation_hz < np.inf and 0 <= depth <= 1 and times.ndim == 1
                and times.size and np.isfinite(times).all(), 'Invalid modulation or clock')
        # Fourier balance. The modulated skew exchange links adjacent orders only.
        omega = tau*modulation_hz*np.arange(-order, order+1)
        modulation = pair.exchange*depth*.5*np.array([[0., -1.], [1., 0.]])
        adjacent = np.eye(omega.size, k=1)
        matrix = (np.diag(1j*np.repeat(omega, 2))-np.kron(np.eye(omega.size), pair.generator())
                  -np.kron(adjacent+adjacent.T, modulation))
        force = np.zeros(matrix.shape[0])
        force[2*order] = 1.
        modes = np.linalg.solve(matrix, force).reshape(-1, 2)
        return modes.T@np.exp(1j*np.outer(omega, times))

    def mobility(self, pair: ResonatorPair, mass_kg: float) -> complex:
        """Carrier velocity per newton, force applied to the bar only."""
        require(0 < mass_kg < np.inf, 'Invalid modal mass')
        return np.linalg.solve(-pair.generator(), [1/(2*mass_kg), 0.])[0]

    def free(self, pair: ResonatorPair, time_s: float):
        """Two amplitudes after a unit initial bar velocity."""
        require(0 <= time_s < np.inf, 'Invalid decay time')
        return expm(time_s*pair.generator())[:, 0]


class SplitModes:
    def pair(self, center_hz: float, separation_hz: float, angle: float, loss: float, times_s):
        """Return separately observable analytic partials at a common decay."""
        times = np.asarray(times_s)
        require(0 <= separation_hz/2 < center_hz < np.inf and isfinite(angle)
                and 0 <= loss < np.inf and times.ndim == 1 and times.size
                and np.isfinite(times).all() and min(times) >= 0, 'Invalid split modes')
        hz = center_hz+np.array([-.5, .5])*separation_hz
        weights = np.array([cos(angle), sin(angle)])
        return weights[:, None]*np.exp(np.outer(1j*tau*hz-loss, times))

    def spacing(self, frequencies_hz) -> float:
        """Fit a free intercept and common spacing to consecutive upper modes."""
        f = np.asarray(frequencies_hz, float)
        require(f.ndim == 1 and len(f) >= 3 and np.isfinite(f).all() and f[0] > 0
                and np.all(np.diff(f) > 0), 'Expected increasing consecutive partials')
        indices = np.arange(len(f))-(len(f)-1)/2
        return float((indices@f)/(indices@indices))


class BoxResponseConfig(Config):
    def get_resonator_response_class(self): return ResonatorResponse
    def get_split_modes_class(self): return SplitModes

    def configure(self):
        super().configure()
        self.register(ResonatorResponse, self.get_resonator_response_class(), singleton=True)
        self.register(SplitModes, self.get_split_modes_class(), singleton=True)
