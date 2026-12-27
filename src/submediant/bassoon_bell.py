"""Offline pressure loop and nonlinear taper output, after Breathz.

See the bassoon bell study for upstream attribution and operating limits.
"""

from dataclasses import dataclass
from math import exp, pi, tan, tau

import numpy as np
from pyiv import Config
from scipy.signal import lfilter

from .component_model import integer, require


@dataclass(frozen=True)
class TaperedReed:
    rate_hz: int
    period_frames: int
    return_gain: float
    smoothing: float
    embouchure: float
    brightness: float

    def __post_init__(self):
        integer(self.rate_hz, 8000, 192000, 'sample rate')
        integer(self.period_frames, 16, self.rate_hz, 'bore period')
        require(0 <= self.return_gain < 1 and 0 < self.smoothing <= 1
                and 0 <= self.embouchure <= 1 and 0 <= self.brightness <= 1,
                'Invalid reed or delay controls')


class BeatingValve:
    """Return pressure at the slit and traveling wave before coloration."""

    def trace(self, reed: TaperedReed, breath):
        drive = np.asarray(breath, dtype=float)
        require(drive.ndim == 1 and drive.size and ((0 <= drive) & (drive <= 1)).all(),
                'Expected normalized breath')
        mouth = np.minimum(1., 12*drive)*(.44+.204*drive)
        slope = .56+.22*reed.embouchure+.119*drive
        rest = np.clip(.89-slope*mouth, .30, .74)
        # Each round trip depends only on the previous round trip. Carry
        # the delay loss and DC-blocking states across the block boundary.
        forward = np.zeros_like(mouth)
        wave = np.empty_like(mouth)
        pressure = np.empty_like(mouth)
        n = reed.period_frames
        loss = dc = np.zeros(1)
        for start in range(0, len(drive), n):
            s = slice(start, start+n)
            incoming = forward[start-n:start][:len(drive[s])] if start else forward[s]
            wave[s], loss = lfilter([reed.smoothing*reed.return_gain],
                                    [1., reed.smoothing-1], incoming, zi=loss)
            pressure[s], dc = lfilter([1., -1.], [1., -.995], wave[s], zi=dc)
            drop = pressure[s]-mouth[s]
            forward[s] = mouth[s]+drop*np.clip(rest[s]-slope[s]*drop, -.98, .98)
        return pressure, wave


def _resonator(samples, normalized_hz, damping, *, low=False):
    # Bilinear discretization of a unit second-order low or band pass.
    w = tan(pi*normalized_hz)
    numerator = [w*w, 2*w*w, w*w] if low else [w, 0., -w]
    return lfilter(numerator, [1+w*w+w*damping, 2*(w*w-1), 1+w*w-w*damping], samples)


class TaperRadiation:
    """Shape the returned motion outside the feedback path, below filter saturation."""

    def render(self, reed: TaperedReed, wave, breath, resonance_hz: float):
        rate = reed.rate_hz
        require(60 <= resonance_hz <= .42*rate, 'Unresolved bell resonance')
        gain = 1-exp(-tau*max(60/rate, 1.5/reed.period_frames))

        def smooth(x):
            return lfilter([gain], [1., gain-1], x)

        def limited(x):
            return np.clip(2.3*x, -1.6, 1.6)

        drive = np.clip(wave*1.35*(.14+.96*breath), -4., 4.)
        ac = lfilter([1., -1.], [1., -.997], drive)
        bite = (.75+1.10*reed.embouchure+.8075*breath)*(.35+.65*reed.brightness)
        u = limited(ac)
        tip = np.clip(u*(1+1.25*bite), -1.5, 1.5)
        products = bite*u*(1.75*u-.5*limited(smooth(ac)))
        source = (tip-4*tip**3/27+products)/(2.3*(1+.60*bite))
        nasal = _resonator(source, (1250+500*reed.embouchure)/rate, .45)
        mixed = .8*source+.45*(.45+.75*reed.embouchure)*nasal
        body = lfilter([.996, -.996], [1., -.996], mixed)
        shaped = (body+.35/2.3*limited(body)*limited(smooth(body))
                  +.48*_resonator(body, resonance_hz/rate, .8)
                  +.09*_resonator(body, 1900/rate, .9))
        cutoff = 4*(.55+.75*reed.brightness)/reed.period_frames
        output = _resonator(shaped, max(60/rate, cutoff), 1.25, low=True)
        return np.clip(lfilter([.996, -.996], [1., -.996], output), -4., 4.)


class TaperVoice:
    def __init__(self, valve: BeatingValve, radiation: TaperRadiation):
        self.valve, self.radiation = valve, radiation

    def render(self, reed: TaperedReed, breath, resonance_hz: float):
        levels = np.asarray(breath, dtype=float)
        pressure, wave = self.valve.trace(reed, levels)
        return pressure, self.radiation.render(reed, wave, levels, resonance_hz)


class BassoonBellConfig(Config):
    def get_beating_valve_class(self): return BeatingValve
    def get_taper_radiation_class(self): return TaperRadiation
    def get_taper_voice_class(self): return TaperVoice

    def configure(self):
        super().configure()
        self.register(BeatingValve, self.get_beating_valve_class(), singleton=True)
        self.register(TaperRadiation, self.get_taper_radiation_class(), singleton=True)
        self.register(TaperVoice, self.get_taper_voice_class(), singleton=True)
