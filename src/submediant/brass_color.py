"""Isolated digital brass tone controls, adapted from GreasyCratez/Brazz.

MIT, copyright (c) 2026 GreasyCratez. See docs/inspiration/brazz-license.txt.
"""
from dataclasses import dataclass
from math import copysign, exp, pi, tan

import numpy as np
from scipy.signal import lfilter

from .brass_attack import BrassAttackConfig
from .component_model import integer, number, require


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


@dataclass(frozen=True)
class BrassCutoff:
    """Held-note envelope for the Brazz diode, without wheel, glide or LFO."""

    base_hz: float = 3800.
    attack_ms: float = 72.
    decay_ms: float = 680.
    sustain: float = .44
    depth: float = .46
    key_tracking: float = .5
    velocity_bloom: float = .68

    def __post_init__(self):
        number(self.base_hz, 1., 48000., 'base cutoff')
        number(self.attack_ms, 0., 60000., 'attack')
        number(self.decay_ms, 0., 60000., 'decay')
        number(self.sustain, 0., 1., 'sustain')
        number(self.depth, -1., 1., 'cutoff depth')
        number(self.key_tracking, 0., 1., 'key tracking')
        number(self.velocity_bloom, 0., 1., 'velocity bloom')

    def held(self, key: int, velocity: float, rate_hz: int, frames: int, block_frames: int):
        """Sample the evolving envelope at each block entrance, including frame zero."""
        integer(key, 0, 127, 'MIDI key')
        number(velocity, .01, 1., 'velocity')
        integer(rate_hz, 8000, 384000, 'sample rate')
        integer(frames, 1, rate_hz*240, 'frame count')
        integer(block_frames, 1, rate_hz, 'block size')

        # The host rounds the one-pole memory to float32 on every sample.
        f = np.float32

        def coefficient(ms, shape):
            seconds = max(f(.0004), f(ms)*f(.001)/f(shape))
            return f(1)-f(exp(-f(1)/(seconds*f(rate_hz))))

        attack = coefficient(self.attack_ms, 1.5)
        decay = coefficient(self.decay_ms, 3.8)
        sustain = f(self.sustain)
        bloom = 1-.65*self.velocity_bloom*(1-velocity)
        offset = self.key_tracking*(key-60)/12 + 1.4*(bloom-.6)
        values = np.empty((frames+block_frames-1)//block_frames)
        value = f(0)
        rising = True
        for block in range(len(values)):
            values[block] = self.base_hz*2**(offset+3.8*self.depth*float(value))
            for _ in range(block_frames):
                if rising:
                    value += attack*(f(1.22)-value)
                    if value >= 1:
                        value = f(1)
                        rising = False
                else:
                    value += decay*(sustain-value)
                    if abs(value-sustain) < f(.0005):
                        value = sustain
                        break
        return np.clip(values, 30., .43*rate_hz)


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
    def get_brass_cutoff(self): return BrassCutoff()
    def get_diode_lowpass_class(self): return DiodeLowpass

    def configure(self):
        super().configure()
        self.register(BellShelf, self.get_bell_shelf_class(), singleton=True)
        self.register_instance(BrassCutoff, self.get_brass_cutoff())
        self.register(DiodeLowpass, self.get_diode_lowpass_class(), singleton=True)
