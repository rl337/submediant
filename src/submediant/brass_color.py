"""Isolated digital brass tone controls, adapted from GreasyCratez/Brazz.

MIT, copyright (c) 2026 GreasyCratez. See docs/inspiration/brazz-license.txt.
"""
from math import copysign, pi, tan

import numpy as np
from scipy.signal import lfilter

from .brass_attack import BrassAttackConfig
from .component_model import require


def _input(samples):
    x = np.asarray(samples, float)
    require(x.ndim == 1 and x.size and np.isfinite(x).all(), 'Expected a finite mono signal')
    return x


class BellShelf:
    """Mix the direct bore wave with its high-pass residual at the model clock."""
    def radiate(self, samples, flare: float):
        require(0 <= flare <= 1, 'Invalid flare')
        x = _input(samples)
        low = lfilter([.16], [1., -.84], x)
        return (1+.4*flare)*x-.85*flare*low


class DiodeLowpass:
    """Trapezoidal state-variable filter with nonlinear band integrator memory."""
    @staticmethod
    def _limit(x):
        if abs(x) > 3.5:
            return copysign(1., x)
        return x*(27+x*x)/(27+9*x*x)

    def filter(self, samples, rate_hz: int, cutoff_hz: float, q: float, drive: float):
        require(type(rate_hz) is int and 22 <= cutoff_hz <= .44*rate_hz
                and .5 <= q <= 18 and 0 <= drive <= 1, 'Invalid diode settings')
        x = _input(samples)
        gain = 1+2.8*drive
        step = tan(pi*cutoff_hz/rate_hz)
        scale = 1/(1+step*(step+1/q))
        band = low = 0.
        output = np.empty_like(x)
        for i, sample in enumerate(x):
            source = self._limit(float(sample)*gain)
            middle = (band+step*(source-low))*scale
            output[i] = low+step*middle
            low += 2*step*middle
            band = 1.176*self._limit(.85*(2*middle-band))
        return output


class BrassColorConfig(BrassAttackConfig):
    def get_bell_shelf_class(self): return BellShelf
    def get_diode_lowpass_class(self): return DiodeLowpass

    def configure(self):
        super().configure()
        self.register(BellShelf, self.get_bell_shelf_class(), singleton=True)
        self.register(DiodeLowpass, self.get_diode_lowpass_class(), singleton=True)
