"""Offline reciprocal loading and parallel delay-bank response."""
from dataclasses import dataclass
from math import floor, pi, prod, tan

import numpy as np
from pyiv import Config
from scipy.signal import lfilter

from .component_model import require
from .luthier_bridge import MechanicalSystem


@dataclass(frozen=True)
class ResonantMode:
    hz: float
    mass_kg: float
    loss_per_s: float

    def __post_init__(self):
        require(0 < self.hz < np.inf and 0 < self.mass_kg < np.inf and
                0 <= self.loss_per_s < np.inf, 'Invalid passive mode')


@dataclass(frozen=True)
class ElasticLink:
    first: int
    second: int
    stiffness_n_m: float


class ModalLoad:
    """Passive lumped modes joined by springs. Each coordinate is a force port."""

    def assemble(self, modes: tuple[ResonantMode, ...],
                 links: tuple[ElasticLink, ...]) -> MechanicalSystem:
        n = len(modes)
        require(1 <= n <= 64, 'Invalid mode count')
        mass = np.array([m.mass_kg for m in modes], float)
        damping = 2*mass*np.array([m.loss_per_s for m in modes])
        stiffness = np.diag(mass*(2*pi*np.array([m.hz for m in modes]))**2)
        for link in links:
            i, j, k = link.first, link.second, link.stiffness_n_m
            require(type(i) is type(j) is int and 0 <= i < n and 0 <= j < n and
                    i != j and 0 < k < np.inf, 'Invalid spring endpoints or stiffness')
            stiffness[i, i] += k
            stiffness[j, j] += k
            stiffness[i, j] -= k
            stiffness[j, i] -= k
        return MechanicalSystem(np.diag(mass), stiffness, np.diag(damping), np.eye(n))

    def poles(self, system: MechanicalSystem) -> np.ndarray:
        """Positive-frequency damped poles ordered by ascending frequency."""
        n = len(system.mass)
        restoring = np.linalg.solve(system.mass, -np.hstack((system.stiffness, system.damping)))
        state = np.vstack((np.eye(n, 2*n, k=n), restoring))
        roots = np.linalg.eigvals(state)
        positive = roots[roots.imag > 0]
        return positive[np.argsort(positive.imag)]


@dataclass(frozen=True)
class LowPass:
    hz: float
    q: float
    gain: float

    def coefficients(self, rate_hz):
        require(0 < self.hz < rate_hz/2 and 0 < self.q < np.inf and
                0 <= self.gain < np.inf, 'Invalid low-pass controls')
        g = tan(pi*self.hz/rate_hz)
        return (self.gain*g*g*np.array([1., 2., 1.]),
                np.array([1+g/self.q+g*g, 2*(g*g-1), 1-g/self.q+g*g]))


@dataclass(frozen=True)
class ParallelLane:
    delay_samples: float
    feedback: float
    loop: LowPass
    output: LowPass


class ParallelResponse:
    """Stationary, dispersion-free lane with a separate bank activity clock."""

    def observe(self, lane: ParallelLane, rate_hz: float, excitation, gains, active):
        x, level, enabled = np.asarray(excitation), np.asarray(gains), np.asarray(active)
        require(x.ndim == 1 and x.size and x.shape == level.shape == enabled.shape and
                enabled.dtype == bool and np.isfinite(x).all() and np.isfinite(level).all() and
                (level >= 0).all() and not level[~enabled].any() and 0 < rate_hz < np.inf and
                2 <= lane.delay_samples <= 65536 and 0 <= lane.feedback < 1,
                'Invalid bank clock, drive or stationary loop')
        # Third-order Lagrange interpolator and one unit-delay dispersion state.
        start = floor(lane.delay_samples)
        offset = lane.delay_samples-start+1
        taps = np.array([prod((offset-j)/(i-j) for j in range(4) if j != i)
                         for i in range(4)])
        b, a = lane.loop.coefficients(rate_hz)
        numerator = np.pad(lane.feedback*np.convolve(b, taps), (start, 0))
        denominator = -numerator.copy()
        denominator[:len(a)] += a
        signal = np.zeros(x.size)
        if enabled.any():
            returned = lfilter(numerator, denominator, x[enabled])
            signal[enabled] = lfilter(*lane.output.coefficients(rate_hz), returned)
        return signal*level


class BridgeLoadingConfig(Config):
    def get_modal_load_class(self): return ModalLoad
    def get_parallel_response_class(self): return ParallelResponse

    def configure(self):
        super().configure()
        self.register(ModalLoad, self.get_modal_load_class(), singleton=True)
        self.register(ParallelResponse, self.get_parallel_response_class(), singleton=True)
