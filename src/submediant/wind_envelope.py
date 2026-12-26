"""Estimate a wind attack from measurements of other breath ramps."""
from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import median

from scipy.interpolate import PchipInterpolator

from .component_model import require


@dataclass(frozen=True)
class PressureRise:
    """Time to first pressure crossing, then time to reach a second threshold."""
    ramp_ms: float
    early_ms: float
    growth_ms: float

    def __post_init__(self):
        require(all(isfinite(v) and v >= 0 for v in (self.ramp_ms, self.early_ms, self.growth_ms)),
                "Expected finite nonnegative pressure timing")


class WindEnvelope:
    """Interpolate within a calibrated range for a single fixed geometry.

    Callers select the threshold levels and supply calibration measurements.
    Predictions use only the duration of the new breath ramp.
    """
    implementation_id = "submediant.wind-envelope-pchip-v1"

    def integrated(self, ramp_ms: float, distance_mm: float, reference_ramp_ms: float,
                   reference_distance_mm: float, reference_growth_ms: float) -> float:
        """Match the time integral of normalized pressure times edge distance.

        A linear ramp reaches unit pressure, then holds it. Growth excludes
        the jet transit time in both the calibration and the returned delay.
        """
        require(all(isfinite(v) and v > 0 for v in (ramp_ms, distance_mm, reference_ramp_ms,
                                                   reference_distance_mm, reference_growth_ms)),
                "Expected positive finite calibration and geometry")
        t = reference_growth_ms
        if t <= reference_ramp_ms:
            integral = t*t/(2*reference_ramp_ms)
        else:
            integral = t-reference_ramp_ms/2
        required = integral*reference_distance_mm/distance_mm
        return sqrt(2*ramp_ms*required) if required <= ramp_ms/2 else required+ramp_ms/2

    def linear(self, short: PressureRise, long: PressureRise, ramp_ms: float) -> float:
        require(short.ramp_ms < ramp_ms < long.ramp_ms, "Expected an interior ramp")
        weight = (ramp_ms-short.ramp_ms)/(long.ramp_ms-short.ramp_ms)
        return ((1-weight)*(short.early_ms + short.growth_ms)
                + weight*(long.early_ms + long.growth_ms))

    def curve(self, times_ms: tuple[float, ...], values_ms: tuple[float, ...], ramp_ms: float) -> float:
        """Shape-preserving interpolation of time observations, including signed lags."""
        require(len(times_ms) == len(values_ms) >= 2 and times_ms[0] >= 0
                and times_ms[0] < ramp_ms < times_ms[-1], "Expected paired data and an interior ramp")
        # PCHIP validates finite samples and strictly increasing times.
        return float(PchipInterpolator(times_ms, values_ms, extrapolate=False)(ramp_ms))

    def curved(self, points: tuple[PressureRise, ...], outputs_ms: tuple[float, ...],
               ramp_ms: float) -> float:
        """Fit early crossing and growth separately, with a median pressure-to-sound lag."""
        require(len(points) == len(outputs_ms) >= 2 and all(isfinite(v) and v >= 0 for v in outputs_ms),
                "Expected a sound onset for each pressure rise")
        times = tuple(p.ramp_ms for p in points)
        early = self.curve(times, tuple(p.early_ms for p in points), ramp_ms)
        growth = self.curve(times, tuple(p.growth_ms for p in points), ramp_ms)
        lag = median(o - p.early_ms - p.growth_ms for p, o in zip(points, outputs_ms, strict=True))
        return early + growth + lag
