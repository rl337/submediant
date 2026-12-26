"""Calibrate attack times from paired pressure and sound observations.

The affine estimates smooth two separate measurements, but their sum can
also be obtained by linear regression on the sums of the two medians.
This decomposition alone cannot identify a causal pressure mechanism.
"""
from dataclasses import dataclass
from statistics import linear_regression

import numpy as np

from .component_model import require
from .wind_envelope import WindEnvelope


@dataclass(frozen=True)
class DryPrediction:
    """One value per threshold, in the time unit of the calibration data."""
    pressure: np.ndarray
    lag: np.ndarray
    matched: np.ndarray
    previous: np.ndarray

    @property
    def affine(self):
        return self.pressure + self.lag


class DryTiming:
    """Fit an affine trend and two shape-preserving controls for one geometry."""
    implementation_id = "submediant.paired-dry-timing-v1"

    def __init__(self, envelope: WindEnvelope):
        self.envelope = envelope

    def predict(self, ramps_ms, pressure, output, ramp_ms: float) -> DryPrediction:
        """Inputs have axes (increasing ramp duration, paired take, threshold).

        Pressure and output must share the same sample clock. Estimate the
        signed delay within each take before combining the observations.
        """
        ramps = np.asarray(ramps_ms, dtype=float)
        p, y = np.asarray(pressure, dtype=float), np.asarray(output, dtype=float)
        require(ramps.ndim == 1 and len(ramps) >= 2 and np.isfinite(ramps).all()
                and np.all(np.diff(ramps) > 0) and ramps[0] >= 0
                and ramps[0] <= ramp_ms <= ramps[-1], "Expected an ordered calibration spanning the ramp")
        require(p.ndim == 3 and p.size and p.shape == y.shape and len(p) == len(ramps)
                and np.isfinite(p).all() and np.isfinite(y).all() and min(p.min(), y.min()) >= 0,
                "Expected paired attack times")
        knots = tuple(ramps)

        def affine(values):
            lines = [linear_regression(knots, column) for column in values.T]
            return np.array([line.intercept + line.slope*ramp_ms for line in lines])

        def interpolate(values):
            if ramp_ms in (ramps[0], ramps[-1]):
                return values[0 if ramp_ms == ramps[0] else -1].copy()
            return np.array([self.envelope.curve(knots, tuple(column), ramp_ms) for column in values.T])

        start, lag, sound = (np.median(group, axis=1) for group in (p, y-p, y))
        return DryPrediction(affine(start), affine(lag), interpolate(sound),
                             interpolate(start) + interpolate(lag))

    def offset(self, seeds, observed, predicted) -> np.ndarray:
        """Median timing correction with equal weight per independent excitation.

        Rows are training attacks and columns are thresholds. A seed with
        more recorded ramp durations must not dominate the calibration.
        """
        ids = np.asarray(seeds)
        y, x = np.asarray(observed, dtype=float), np.asarray(predicted, dtype=float)
        require(ids.ndim == 1 and ids.dtype.kind in "iu" and y.ndim == 2 and y.size
                and y.shape == x.shape and len(ids) == len(y)
                and np.isfinite(y).all() and np.isfinite(x).all(), "Expected paired training observations")
        residual = y-x
        return np.median([np.median(residual[ids == seed], axis=0) for seed in np.unique(ids)], axis=0)
