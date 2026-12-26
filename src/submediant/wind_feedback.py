"""Joint narrow-band pressure and jet measurements on synchronized windows."""
from cmath import phase
from dataclasses import dataclass
from math import hypot, isfinite, sqrt
from typing import Sequence

import numpy as np

from .wind_forecast import fit_within_ramps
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


@dataclass(frozen=True)
class FeedbackFit:
    phase: bool
    center: tuple[float, ...]
    log_slope: float
    weights: tuple[tuple[float, ...], ...]


class FeedbackCorrection:
    """Estimate timing residuals from pressure growth or circular jet-relative phase."""

    @staticmethod
    def _features(ramps_ms, readings, phase):
        ramps = np.asarray(ramps_ms, dtype=float)
        require(len(readings) > 0 and ramps.shape == (len(readings),)
                and np.isfinite(ramps).all() and (ramps > 0).all(), 'Invalid paired ramps')
        if phase:
            angles = np.array([r.pressure_lead_rad for r in readings], dtype=float)
            require(np.isfinite(angles).all(), 'Unresolved relative phase')
            return ramps, np.column_stack((np.cos(angles), np.sin(angles)))
        gains = np.array([r.pressure_pa.growth for r in readings], dtype=float)
        require(np.isfinite(gains).all() and (gains > 0).all(), 'Unresolved pressure growth')
        return ramps, np.log(gains[:, None])

    def fit(self, ramps_ms: np.ndarray, readings: Sequence[FeedbackReading], residuals: np.ndarray,
            *, phase: bool, penalty: float) -> FeedbackFit:
        ramps, features = self._features(ramps_ms, readings, phase)
        return FeedbackFit(phase, *fit_within_ramps(ramps, features, residuals, phase, penalty))

    def predict(self, model: FeedbackFit, ramps_ms: np.ndarray,
                readings: Sequence[FeedbackReading]) -> np.ndarray:
        ramps, features = self._features(ramps_ms, readings, model.phase)
        return (features - model.center - model.log_slope*np.log(ramps[:, None])) @ model.weights


class FeedbackMeterConfig(WindAcousticsConfig):
    def get_wave_separator_class(self): return WaveSeparator
    def get_feedback_correction_class(self): return FeedbackCorrection
    def get_feedback_meter_class(self): return FeedbackMeter

    def configure(self):
        super().configure()
        self.register(FeedbackMeter, self.get_feedback_meter_class(), singleton=True)
        self.register(FeedbackCorrection, self.get_feedback_correction_class(), singleton=True)
        self.register(WaveSeparator, self.get_wave_separator_class(), singleton=True)


@dataclass(frozen=True)
class InterfaceWaves:
    outgoing_pa: np.ndarray
    incoming_pa: np.ndarray


class WaveSeparator:
    """Plane-wave projection at the flow face and half tick of a staggered grid."""
    def separate(self, pressure_pa: np.ndarray, flow_m3_s: np.ndarray,
                 impedance_pa_s_m3: float) -> InterfaceWaves:
        p = np.asarray(pressure_pa, dtype=float)
        q = np.asarray(flow_m3_s, dtype=float)
        require(q.ndim == 1 and q.size and p.shape == (len(q)+1, 2)
                and np.isfinite(p).all() and np.isfinite(q).all()
                and isfinite(impedance_pa_s_m3) and impedance_pa_s_m3 > 0,
                'Expected pressures on both sides and intervening flows')
        midpoint = p.mean(axis=1)
        shared = (midpoint[1:]+midpoint[:-1])*.25
        directed = q*(impedance_pa_s_m3*.5)
        return InterfaceWaves(shared+directed, shared-directed)
