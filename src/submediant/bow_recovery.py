"""Unique-root bow friction and cooling of a lifted, uniformly heated film."""
from dataclasses import dataclass
from math import exp, isfinite, pi

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class SlipSolution:
    velocity_m_s: float
    residual_m_s: float
    iterations: int
    converged: bool


class BowFriction:
    """Normalized Gaussian friction law from Willemsen's BowedStringJUCE."""

    def solve(self, drive_m_s: float, gain: float, curvature: float, previous_m_s: float,
              max_steps: int = 32, tolerance: float = 1e-13) -> SlipSolution:
        integer(max_steps, 1, 1024, 'iteration bound')
        require(all(map(isfinite, (drive_m_s, previous_m_s, curvature, tolerance)))
                and 0 <= gain < exp(1.5)/2 and curvature > 0 and tolerance > 0,
                'Expected monotone friction law and finite velocities')
        lo, hi = sorted((0., drive_m_s))
        q = min(hi, max(lo, previous_m_s))
        for step in range(1, max_steps+1):
            exponent = curvature*q*q
            weight = gain*exp(-exponent)
            residual = (1+weight)*q-drive_m_s
            if abs(residual) <= tolerance:
                return SlipSolution(q, residual, step, True)
            if residual > 0:
                hi = q
            else:
                lo = q
            if step < max_steps:
                slope = 1+weight*(1-2*exponent)
                trial = q-residual/slope
                q = trial if lo < trial < hi else (lo+hi)/2
        return SlipSolution(q, residual, max_steps, False)


class LayerCooling:
    """Mean excess heat during rest, with one insulated face and one heat sink."""

    def retain(self, seconds: float, slow_s: float, modes: int) -> float:
        integer(modes, 1, 4096, 'diffusion modes')
        require(0 <= seconds < np.inf and 0 < slow_s < np.inf, 'Invalid cooling times')
        # Preserve the uniform initial condition exactly at t=0. The unresolved
        # short-time tail is bounded by the omitted initial spectral mass.
        if seconds == 0:
            return 1.
        squares = np.arange(1, 2*modes, 2, dtype=float)**2
        return float(8/pi**2*np.sum(np.exp(-seconds/slow_s*squares)/squares))


class BowRecoveryConfig(Config):
    def get_bow_friction_class(self): return BowFriction
    def get_layer_cooling_class(self): return LayerCooling

    def configure(self):
        super().configure()
        self.register(BowFriction, self.get_bow_friction_class(), singleton=True)
        self.register(LayerCooling, self.get_layer_cooling_class(), singleton=True)
