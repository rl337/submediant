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


class BrassVoices:
    """Reduced brass references for isolated starts, with fresh state per call."""
    def _clock(self, pitch_hz, rate_hz, frames):
        require(type(rate_hz) is int and type(frames) is int and frames > 0
                and 0 < pitch_hz < rate_hz / 4, 'Invalid brass clock')
        return np.arange(frames) / rate_hz

    def lip(self, pressure_pa: float, pitch_hz: float, rate_hz: int, frames: int) -> np.ndarray:
        """Single locked mode with saturating growth and unilateral lip closure."""
        require(0 < pressure_pa < np.inf, 'Invalid blowing pressure')
        t = self._clock(pitch_hz, rate_hz, frames)
        # Normal form dr/dt = (growth - r²)r in units of 3 ms.
        growth = pressure_pa/2000 - .5
        inverse = .025**-2
        if growth == 0:
            amplitude = (inverse + 2*t/.003)**-.5
        else:
            decay = np.exp(np.minimum(0., 2*growth*t/.003))
            back = np.exp(np.minimum(0., -2*growth*t/.003))
            amplitude = np.sqrt(decay/(inverse*back+(decay-back)/growth))
        aperture = np.maximum(-.4, amplitude*np.sin(2*np.pi*pitch_hz*t))
        return aperture*np.sqrt(2*pressure_pa/1.2)

    def hybrid(self, drive: float, pitch_hz: float, rate_hz: int, frames: int) -> np.ndarray:
        """Combine a lip and a band-limited ramp into a saturating resonant delay."""
        require(0 <= drive <= 1, 'Invalid brass drive')
        t = self._clock(pitch_hz, rate_hz, frames)
        lip = self.lip(3000., pitch_hz, rate_hz, frames) / np.sqrt(2*3000./1.2)
        ramp = sum(np.sin(2*np.pi*n*pitch_hz*t)/n
                   for n in range(1, min(40, int(rate_hz/(2*pitch_hz)))))
        y = (lip*.4+ramp*.6)*(1-np.exp(-t/.02))
        period = round(rate_hz/pitch_hz)
        for i in range(period, frames):
            y[i] += .3*y[i-period]
        return np.tanh((1+drive)*y)


class BoreTransport:
    """Lossless plane wave propagation sampled relative to linear flight time."""
    def transmit(self, pressure_pa, rate_hz: float, distance_m: float, *,
                 speed_ms: float, density: float, beta: float) -> np.ndarray:
        wave = np.asarray(pressure_pa, dtype=float)
        require(wave.ndim == 1 and len(wave) >= 2 and np.isfinite(wave).all()
                and wave[0] == wave[-1] == 0, 'Expected a pressure pulse with quiet endpoints')
        require(0 <= distance_m < np.inf and all(0 < v < np.inf for v in
                (rate_hz, speed_ms, density, beta)), 'Invalid medium or distance')
        ticks = np.arange(len(wave))
        arrival = ticks - (rate_hz * beta * distance_m / (density * speed_ms**3)) * wave
        require(np.all(np.diff(arrival) > 0), 'Crossed characteristics require a shock solver')
        return np.interp(ticks, arrival, wave)


class BrassAttackConfig(Config):
    def get_brass_meter_class(self): return BrassMeter

    def get_brass_voices_class(self): return BrassVoices
    def get_bore_transport_class(self): return BoreTransport

    def configure(self):
        super().configure()
        self.register(BrassMeter, self.get_brass_meter_class(), singleton=True)
        self.register(BrassVoices, self.get_brass_voices_class(), singleton=True)
        self.register(BoreTransport, self.get_bore_transport_class(), singleton=True)
