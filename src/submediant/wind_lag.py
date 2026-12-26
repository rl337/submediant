"""Subsample crossing times and breath-ramp calibration from paired traces."""
from math import isfinite
from statistics import median

from .component_model import require
from .wind_envelope import WindEnvelope


class EnergyCrossing:
    """Locate the rising zero of a threshold residual between adjacent samples."""
    implementation_id = "submediant.linear-energy-crossing-v1"

    def frame(self, first_above: int, left: float, right: float) -> float:
        require(type(first_above) is int and first_above > 0 and
                isfinite(left) and isfinite(right) and left <= 0 < right,
                "Expected a rising crossing bracket")
        # Scale both distances before adding so a large swing cannot overflow.
        scale = max(-left, right)
        a, b = -left/scale, right/scale
        return first_above-1 + a/(a+b)


class RampCurve:
    """Interpolate median pressure timing and paired output delay separately.

    Each row is an increasing ramp duration in ms and each column is a take.
    The two matrices hold paired times in ms for one threshold. Lag may be
    negative because the pressure and output channels normalize independently.
    """
    implementation_id = "submediant.paired-ramp-delay-v1"

    def __init__(self, envelope: WindEnvelope):
        self.envelope = envelope

    def predict_ms(self, ramps_ms: tuple[float, ...], pressure_ms: tuple[tuple[float, ...], ...],
                   output_ms: tuple[tuple[float, ...], ...], ramp_ms: float) -> float:
        require(len(ramps_ms) == len(pressure_ms) == len(output_ms) and len(ramps_ms) >= 2,
                "Missing calibration ramps")
        count = len(pressure_ms[0])
        pressure, delays = [], []
        for a, b in zip(pressure_ms, output_ms, strict=True):
            require(0 < count == len(a) == len(b) and
                    all(isfinite(t) and t >= 0 for group in (a, b) for t in group),
                    "Incomplete or invalid attack pair")
            pressure.append(median(a))
            delays.append(median(y-x for x, y in zip(a, b, strict=True)))
        return (self.envelope.curve(ramps_ms, tuple(pressure), ramp_ms)
                + self.envelope.curve(ramps_ms, tuple(delays), ramp_ms))
