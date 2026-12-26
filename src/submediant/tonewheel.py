"""Continuous complex pickups and octave foldback on a synthetic organ bus."""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class WheelLayout:
    """Contiguous semitone slots with explicit physical leakage addresses."""
    low: int
    frequencies_hz: tuple[float, ...]
    donors: tuple[int, ...]

    def __post_init__(self):
        count = len(self.frequencies_hz)
        require(type(self.low) is int and count >= 12 and len(self.donors) == count,
                "Expected at least one octave with one donor per pickup")
        require(all(isfinite(f) and f > 0 for f in self.frequencies_hz), "Invalid wheel frequency")
        require(all(type(d) is int and self.low <= d < self.low+count for d in self.donors),
                "Donor outside wheel bank")


@dataclass(frozen=True)
class WheelContact:
    """Unfolded slot requested by key plus drawbar, active on [start, stop)."""
    request: int
    start: int
    stop: int
    gain: float

    def __post_init__(self):
        require(all(type(i) is int for i in (self.request, self.start, self.stop))
                and 0 <= self.start < self.stop and isfinite(self.gain), "Invalid wheel contact")


class TonewheelBank:
    """A fresh rotation clock per mix, shared by every contact in that mix."""
    implementation_id = "submediant.tonewheel-bank-v1"

    def route(self, layout: WheelLayout, request: int) -> tuple[int, int]:
        require(type(request) is int, "Expected integer slot")
        high = layout.low + len(layout.frequencies_hz) - 1
        if request < layout.low:
            request = layout.low + (request-layout.low) % 12
        elif request > high:
            request = high - (high-request) % 12
        return request, layout.donors[request-layout.low]

    def rotate(self, frequency_hz: float, frames: int, rate_hz: int, *,
               ripple_hz: float = 0., amplitude_rad: float = 0.) -> np.ndarray:
        """Return unit phasors from zero phase, integrating speed at sample midpoints."""
        require(type(frames) is int and frames > 0 and type(rate_hz) is int and rate_hz > 0,
                "Expected positive frame count and sample rate")
        require(0 <= ripple_hz < rate_hz/2 and isfinite(amplitude_rad), "Invalid phase ripple")
        deviation = amplitude_rad*ripple_hz
        require(abs(deviation) < frequency_hz < rate_hz/2-abs(deviation),
                "Wheel speed must stay positive and below Nyquist")
        steps = np.ones(frames, complex)
        if deviation:
            times = (np.arange(frames-1)+.5)/rate_hz
            speed = frequency_hz + deviation*np.cos(2*np.pi*ripple_hz*times)
            steps[1:] = np.exp(2j*np.pi*speed/rate_hz)
        else:
            steps[1:] = np.exp(2j*np.pi*frequency_hz/rate_hz)
        return np.cumprod(steps)

    def mix(self, layout: WheelLayout, contacts: tuple[WheelContact, ...],
            frames: int, rate_hz: int, *, leakage: float) -> np.ndarray:
        """Return carrier and leakage columns separately on one absolute sample clock."""
        require(isfinite(leakage) and leakage >= 0, "Invalid leakage")
        bank = [self.rotate(f, frames, rate_hz) for f in layout.frequencies_hz]
        signal = np.zeros((frames, 2), complex)
        for contact in contacts:
            require(contact.stop <= frames, "Contact exceeds pickup buffer")
            main, side = self.route(layout, contact.request)
            active = slice(contact.start, contact.stop)
            signal[active, 0] += contact.gain * bank[main-layout.low][active]
            signal[active, 1] += leakage * contact.gain * bank[side-layout.low][active]
        return signal


class TonewheelConfig(Config):
    def get_tonewheel_bank_class(self): return TonewheelBank

    def configure(self):
        super().configure()
        self.register(TonewheelBank, self.get_tonewheel_bank_class(), singleton=True)
