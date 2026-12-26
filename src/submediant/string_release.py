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
