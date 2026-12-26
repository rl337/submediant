"""Finite-window wind register measurements."""
from dataclasses import dataclass
from math import log2

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class RegisterReading:
    first_hz: float
    last_hz: float
    minimum_db: float
    change_db: float
    state: str


class RegisterMeter:
    """Check two disjoint settled windows against the attack under an ongoing drive."""

    def read(self, samples, rate: int, window: int, *, band=(20., 300.),
             floor_db=-40., tolerance_db=3., drift_cents=100.) -> RegisterReading:
        integer(rate, 8000, 384000, 'sample rate')
        x = np.asarray(samples, dtype=float)
        integer(window, 32, x.size//3, 'analysis length')
        low, high = band
        require(x.ndim == 1 and np.isfinite(x).all() and 0 < low < high < rate/2
                and floor_db < 0 and tolerance_db >= 0 and drift_cents >= 0,
                'Invalid register measurement')
        blocks = np.stack((x[:window], x[-2*window:-window], x[-window:]))
        blocks -= blocks.mean(axis=1, keepdims=True)
        rms = np.sqrt((blocks**2).mean(axis=1))
        require(rms[0] > 0 and np.isfinite(rms).all(), 'No reference level')
        levels = 20*np.log10(np.maximum(rms[1:]/rms[0], 1e-15))
        change = levels[1]-levels[0]
        n = max(65536, window)
        start = int(np.ceil(low*n/rate))
        stop = int(high*n/rate)+1
        require(start < stop, 'No bins in band')
        power = abs(np.fft.rfft(blocks[1:]*np.hanning(window), n))
        frequency = (start+power[:, start:stop].argmax(axis=1))*rate/n
        frequency[rms[1:] == 0] = 0.
        first, last = map(float, frequency)
        if min(levels) < floor_db or change < -tolerance_db or min(first, last) == 0:
            state = 'decay'
        elif change > tolerance_db or abs(1200*log2(last/first)) > drift_cents:
            state = 'unsettled'
        else:
            state = 'sustained'
        return RegisterReading(first, last, float(min(levels)), float(change), state)


class RegisterTracksConfig(Config):
    def get_register_meter_class(self): return RegisterMeter

    def configure(self):
        super().configure()
        self.register(RegisterMeter, self.get_register_meter_class(), singleton=True)
