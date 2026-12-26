"""Joint narrow-band pressure and jet measurements on synchronized windows."""
from cmath import phase
from dataclasses import dataclass
from math import hypot, isfinite, sqrt
from typing import Sequence

import numpy as np

from .component_model import require
from .wind_acoustics import JetQuadrature, WindAcousticsConfig


@dataclass(frozen=True)
class ModeWindow:
    """Local cosine and sine dot products and sum of squares, phase reset at start."""
    start: int
    frames: int
    rate_hz: float
    frequency_hz: float
    cosine: float
    sine: float
    squares: float

    def __post_init__(self):
        require(type(self.start) is int and self.start >= 0 and type(self.frames) is int
                and self.frames >= 2 and isfinite(self.rate_hz)
                and 0 < self.frequency_hz < self.rate_hz/2 and all(map(isfinite, (self.cosine, self.sine, self.squares)))
                and self.squares >= 0 and hypot(self.cosine, self.sine) <=
                sqrt(self.frames*self.squares)*(1+1e-12), 'Invalid mode window')


@dataclass(frozen=True)
class ModeBand:
    phasor: complex
    rms: float
    growth: float | None


@dataclass(frozen=True)
class FeedbackReading:
    pressure_pa: ModeBand
    jet_m_s: ModeBand
    pressure_lead_rad: float | None


class FeedbackMeter:
    def __init__(self, quadrature: JetQuadrature):
        self.quadrature = quadrature

    def project(self, samples: np.ndarray, start: int, rate_hz: float, frequency_hz: float) -> ModeWindow:
        require(samples.ndim == 1 and np.isrealobj(samples) and isfinite(rate_hz)
                and 0 < frequency_hz < rate_hz/2, 'Invalid projection')
        values = samples.astype(float)
        angles = np.arange(values.size)*(2*np.pi*frequency_hz/rate_hz)
        return ModeWindow(start, values.size, rate_hz, frequency_hz,
                          float(values@np.cos(angles)),
                          float(values@np.sin(angles)), float(values@values))

    def compare(self, pressure: Sequence[ModeWindow], jet: Sequence[ModeWindow],
                rate_hz: float, frequency_hz: float, *, floor_pa: float, floor_m_s: float) -> FeedbackReading:
        """Fit both channels relative to the first frame. Growth compares equal halves."""
        n = len(pressure)
        require(n == len(jet) and n > 0 and n % 2 == 0, 'Expected paired even windows')
        require(all(isfinite(x) and x >= 0 for x in (floor_pa, floor_m_s)), 'Invalid noise floor')
        start, width = pressure[0].start, pressure[0].frames
        for i, (p, v) in enumerate(zip(pressure, jet)):
            require(p.start == v.start == start+i*width and p.frames == v.frames == width
                    and p.rate_hz == v.rate_hz == rate_hz
                    and p.frequency_hz == v.frequency_hz == frequency_hz,
                    'Mismatched pressure and jet clocks')

        def band(windows, floor):
            def fit(section):
                a, b = self.quadrature.resolve([(w.cosine, w.sine) for w in section],
                                               width, rate_hz, frequency_hz)
                require(isfinite(a) and isfinite(b), 'Invalid projection fit')
                return complex(a, -b)

            initial = abs(fit(windows[:n//2]))
            growth = abs(fit(windows[n//2:]))/initial if initial > floor else None
            rms = sqrt(sum(w.squares for w in windows)/(width*n))
            return ModeBand(fit(windows), rms, growth)

        p, v = band(pressure, floor_pa), band(jet, floor_m_s)
        lead = None
        if abs(p.phasor) > floor_pa and abs(v.phasor) > floor_m_s:
            lead = phase(p.phasor*v.phasor.conjugate())
        return FeedbackReading(p, v, lead)


class FeedbackMeterConfig(WindAcousticsConfig):
    def get_feedback_meter_class(self): return FeedbackMeter

    def configure(self):
        super().configure()
        self.register(FeedbackMeter, self.get_feedback_meter_class(), singleton=True)
