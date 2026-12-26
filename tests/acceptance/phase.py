"""Score early modal velocity against independent dry flute onset measurements."""
import numpy as np

from submediant.component_model import require
from submediant.wind_forecast import JetCorrection

from .forecast import CLOCKS, ForecastActions, rotate, summarize
from .phase_capture import PhaseCapture


PREDICTIONS = (*CLOCKS, "incumbent")
OBSERVATIONS = {
    "forecast_mode": ("pairs", "training", "margin_frames", "paired_error", "rotated_error",
                      *(sample+"_"+metric for sample in ("fresh", "pool")
                        for metric in ("rows", "primary", "secondary", "residual_digest", "failures"))),
}


def _score(sample, predictions, target, indices, balanced):
    clocks = (*PREDICTIONS, "modal") if "modal" in predictions else PREDICTIONS
    report = summarize(sample, predictions, target, indices, clocks)
    errors = {name: abs(values-target)[indices] for name, values in predictions.items()}
    primary = {k: np.median(v[:, 1]) for k, v in errors.items()}
    secondary = {k: np.median(v[:, ::2]) for k, v in errors.items()}
    trial = primary["candidate"]
    checks = dict(output=primary["output"]-trial > 2,
                  previous=trial < primary["previous"],
                  limit=trial <= 96,
                  secondary=secondary["candidate"] <= secondary["output"]+2,
                  incumbent=trial < primary["incumbent"])
    for key in ("unchanged", "shuffled"):
        checks[key] = primary[key]-trial > (2 if balanced else 0)
    if "modal" in primary:
        checks["modal"] = trial < primary["modal"]
    if balanced:
        checks["matched"] = primary["matched"]-trial > 2
        for key in ("matched", "unchanged"):
            checks[key+"_secondary"] = secondary["candidate"] <= secondary[key]+2
    report[sample+"_failures"] = ",".join(sorted(k for k, ok in checks.items() if not ok)) or "none"
    return report


class PhaseActions:
    def __init__(self, capture: PhaseCapture, clocks: ForecastActions, correction: JetCorrection):
        self.capture, self.clocks, self.correction = capture, clocks, correction

    def forecast_mode(self, *, aim_um: int, training: list, pool: list, fresh: str,
                      signed: bool, penalty: float, balanced: bool):
        records = self.capture.observations(aim_um)
        train = [r for r in records if r.take.grid in training]
        held = [r for r in records if r.take.grid in pool or r.take.grid == fresh]
        require({r.take.grid for r in train} == set(training)
                and {r.take.grid for r in held} == {*pool, fresh} and fresh not in pool,
                "Missing or repeated grid")
        for attr in ("seed", "ramp_ms"):
            require({getattr(r.take, attr) for r in train}.isdisjoint(
                getattr(r.take, attr) for r in held), "Training overlap")
        split = len(train)
        takes = [r.take for r in train+held]
        ramps = np.array([t.ramp_ms for t in takes])
        target = np.array([t.target for t in takes])
        base, predictions = self.clocks.controls(aim_um, ramps, takes[:split], target[:split], balanced)
        residual = target[:split]-base[:split]
        signals = np.array([t.signature for t in takes])
        modes = np.array([r.mode for r in train+held])
        incumbent = self.correction.fit(ramps[:split].copy(), signals[:split].copy(),
                                        residual.copy(), signed=signed, penalty=penalty)
        fit = self.correction.fit(ramps[:split].copy(), modes[:split].copy(), residual.copy(),
                                  signed=signed, penalty=penalty, modal=True)
        # Rotate complete observations within the same ramp, never the dry targets.
        observed = modes[split:]
        rotated = observed[rotate(takes[split:])]
        for name, model, inputs in (("incumbent", incumbent, signals[split:]),
                                    ("candidate", fit, observed), ("shuffled", fit, rotated)):
            change = self.correction.predict(model, ramps[split:].copy(), inputs.copy())
            require(change.shape == base[split:].shape, "Incomplete correction")
            predictions[name] = base[split:]+change
        result = dict(pairs=len(records), training=split, margin_frames=min(r.take.margin for r in records),
                      paired_error=np.max([r.paired_error for r in records]),
                      rotated_error=np.min([r.rotated_error for r in records]))
        indices = [i for i, r in enumerate(held) if r.take.grid == fresh]
        result.update(_score("fresh", predictions, target[split:], indices, balanced))
        if pool:
            result.update(_score("pool", predictions, target[split:], np.arange(len(held)), balanced))
        return result
