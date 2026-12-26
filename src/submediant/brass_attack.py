"""Brass attack and pressure trace diagnostics on uniformly sampled data."""
from dataclasses import dataclass

import numpy as np
from pyiv import Config

from .component_model import require
from .wind_excitation import WindRegister


@dataclass(frozen=True)
class AttackReading:
    onset_ms: int
    high_fraction: float
    registers: tuple[str, ...]


class BrassMeter:
    def __init__(self, register: WindRegister):
        self.register = register

    def attack(self, samples, rate_hz: int, pitch_hz: float, cutoff_hz: float) -> AttackReading:
        y = np.asarray(samples, dtype=float)
        require(type(rate_hz) is int and rate_hz >= 1000 and rate_hz % 1000 == 0
                and 0 < pitch_hz < cutoff_hz < rate_hz / 2
                and y.ndim == 1 and np.isfinite(y).all(), 'Invalid attack')
        tick = rate_hz // 1000
        require(len(y) >= 125 * tick and len(y) % (25 * tick) == 0, 'Incomplete register windows')
        late = y[-125*tick:]
        rms = float(np.sqrt(np.mean(late**2)))
        power = abs(np.fft.rfft((late-late.mean()) * np.hanning(len(late))))**2
        require(rms > 0 and 0 < power.sum() < np.inf, 'Missing steady tone')
        high = np.fft.rfftfreq(len(late), 1/rate_hz) > cutoff_hz
        bins = np.mean(y.reshape(-1, tick)**2, axis=1)
        onset = int(np.flatnonzero(bins > (.1*rms)**2)[0])
        labels = tuple(self.register.classify(w-w.mean(), round(rate_hz/pitch_hz), .01*rms, .8)
                       for w in y.reshape(-1, 25*tick))
        return AttackReading(onset, float(power[high].sum()/power.sum()), labels)

    def cycle(self, samples) -> tuple[int, float]:
        """Peak index and second-to-first amplitude ratio for one periodic record."""
        y = np.asarray(samples, dtype=float)
        require(y.ndim == 1 and len(y) >= 5 and np.isfinite(y).all(), 'Invalid cycle')
        spectrum = abs(np.fft.rfft(y))
        require(spectrum[1] > 0, 'Missing fundamental')
        return int(y.argmax()), float(spectrum[2]/spectrum[1])


class BrassAttackConfig(Config):
    def get_brass_meter_class(self): return BrassMeter

    def configure(self):
        super().configure()
        self.register(BrassMeter, self.get_brass_meter_class(), singleton=True)
