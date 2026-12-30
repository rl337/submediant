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
        x = _input(samples)
        return self.modulated(x, rate_hz, [cutoff_hz], len(x), q, drive)

    def modulated(self, samples, rate_hz: int, cutoffs_hz, block_frames: int,
                  q: float, drive: float, *, low_gain=1., band_gain=0.):
        """Retune at each block boundary, keeping both integrators alive.

        One cutoff per block, including the final partial block. A fresh call
        begins at rest. Linear gains mix the low and band outputs before the
        nonlinear update of the feedback state.
        """
        x = _input(samples)
        cutoffs = np.asarray(cutoffs_hz, dtype=float)
        require(type(rate_hz) is int and type(block_frames) is int and block_frames > 0
                and cutoffs.shape == ((len(x)+block_frames-1)//block_frames,)
                and np.all((22 <= cutoffs) & (cutoffs <= .44*rate_hz))
                and .5 <= q <= 18 and 0 <= drive <= 1
                and np.isfinite([low_gain, band_gain]).all(), 'Invalid diode settings')
        gain = 1+2.8*drive
        band = low = 0.
        output = np.empty_like(x)
        for block, cutoff in enumerate(cutoffs):
            step = tan(pi*float(cutoff)/rate_hz)
            scale = 1/(1+step*(step+1/q))
            start = block*block_frames
            for i in range(start, min(start+block_frames, len(x))):
                source = self._limit(float(x[i])*gain)
                middle = (band+step*(source-low))*scale
                output[i] = low_gain*(low+step*middle)+band_gain*middle
                low += 2*step*middle
                band = 1.176*self._limit(.85*(2*middle-band))
        require(np.isfinite(output).all(), 'Nonfinite diode output')
        return output


class BrassColorConfig(BrassAttackConfig):
    def get_bell_shelf_class(self): return BellShelf
    def get_diode_lowpass_class(self): return DiodeLowpass

    def configure(self):
        super().configure()
        self.register(BellShelf, self.get_bell_shelf_class(), singleton=True)
        self.register(DiodeLowpass, self.get_diode_lowpass_class(), singleton=True)
