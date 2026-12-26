"""Condition a calibrated wind onset estimate on the earliest jet motion."""
from dataclasses import dataclass

import numpy as np

from .component_model import require


@dataclass(frozen=True)
class JetFit:
    signed: bool
    windows: int
    center: tuple[float, ...]
    log_slope: float
    weights: tuple[tuple[float, ...], ...]


class JetCorrection:
    """Fit onset residuals within ramp durations, separately for each threshold.

    Inputs pair mean and RMS velocity in m/s for consecutive equal windows.
    Each training row supplies one vector of measured minus predicted delays.
    Prediction uses only the ramp and early velocity. The returned correction
    uses the same time units as the training residuals.
    """
    implementation_id = "submediant.early-jet-correction-v1"

    @staticmethod
    def _features(ramps_ms, velocities, signed):
        ramps = np.asarray(ramps_ms, dtype=float)
        jet = np.asarray(velocities, dtype=float)
        require(ramps.ndim == 1 and ramps.size > 0 and np.isfinite(ramps).all() and (ramps > 0).all(),
                "Expected finite positive ramps")
        require(jet.ndim == 3 and jet.shape[0] == len(ramps) and jet.shape[1] > 0 and jet.shape[2] == 2
                and np.isfinite(jet).all() and (abs(jet[:, :, 0]) <= jet[:, :, 1]).all(),
                "Expected paired velocity means and RMS")
        rms = np.sqrt(np.mean(jet[:, :, 1]**2, axis=1, keepdims=True))
        require(np.isfinite(rms).all() and (rms > 0).all(), "Missing jet energy")
        features = jet[:, :, 0]/rms if signed else np.log(rms)
        return ramps, features

    def fit(self, ramps_ms: np.ndarray, velocities: np.ndarray, residuals: np.ndarray,
            *, signed: bool, penalty: float) -> JetFit:
        ramps, features = self._features(ramps_ms, velocities, signed)
        targets = np.array(residuals, dtype=float, copy=True)
        require(targets.ndim == 2 and targets.shape[0] == len(ramps) and targets.shape[1] > 0
                and np.isfinite(targets).all(), "Expected paired timing residuals")
        require(np.isfinite(penalty) and penalty >= 0, "Invalid ridge penalty")
        # Remove between-ramp differences so only variation at fixed ramp informs the fit.
        within = features.copy()
        durations = np.unique(ramps)
        require(len(durations) > 1 and len(durations) < len(ramps), "Expected repeated ramp observations")
        for duration in durations:
            group = ramps == duration
            within[group] -= within[group].mean(axis=0)
            targets[group] -= targets[group].mean(axis=0)
        if signed:
            center, slope = features.mean(axis=0), 0.
        else:
            trend = np.column_stack((np.ones(len(ramps)), np.log(ramps)))
            center, slope = np.linalg.lstsq(trend, features, rcond=None)[0]
        gram = within.T @ within + penalty*np.eye(within.shape[1])
        require(np.linalg.matrix_rank(gram) == len(gram), "Unresolved jet correction")
        weights = np.linalg.solve(gram, within.T @ targets)
        return JetFit(signed, np.shape(velocities)[1], tuple(center), float(np.ravel(slope)[0]),
                      tuple(map(tuple, weights)))

    def predict(self, model: JetFit, ramps_ms: np.ndarray, velocities: np.ndarray) -> np.ndarray:
        ramps, features = self._features(ramps_ms, velocities, model.signed)
        require(np.shape(velocities)[1] == model.windows, "Changed prefix width")
        return (features - model.center - model.log_slope*np.log(ramps[:, None])) @ model.weights
