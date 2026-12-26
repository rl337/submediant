"""Replay paired and rotated flute prefixes with independent archived onset targets."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product

import numpy as np

from submediant.component_model import require
from submediant.wind_dry import DryTiming
from submediant.wind_forecast import JetCorrection
from submediant.wind_lag import EnergyCrossing
from submediant.wind_turbulence import JetSignature

from .captures import capture
from .dry import dry_calibration
from .turbulence import TurbulenceActions


CLOCKS = ("output", "matched", "previous", "unchanged", "shuffled", "candidate")
OBSERVATIONS = {
    "forecast_jet": ("training", "margin_frames", "paired_error", "rotated_error",
                     *(sample+"_"+metric for sample in ("fresh", "pool")
                       for metric in ("rows", "primary", "secondary", "residual_digest"))),
}


@dataclass(frozen=True)
class Take:
    grid: str
    seed: int
    ramp_ms: float
    margin: int
    signature: np.ndarray
    wet: np.ndarray
    target: np.ndarray


def rotate(takes):
    groups = {}
    for i, t in enumerate(takes):
        groups.setdefault((t.grid, t.ramp_ms), []).append(i)
    indices = np.empty(len(takes), dtype=int)
    for group in groups.values():
        require(len(group) > 1 and len({takes[i].seed for i in group}) == len(group),
                "Expected independent takes")
        indices[group] = np.roll(group, -1)
    return indices


def summarize(prefix, predictions, target, indices, clocks=CLOCKS):
    # Digest signed errors at every threshold so individual outliers cannot hide behind medians.
    residual = np.stack([predictions[key]-target for key in clocks], axis=1)[indices]
    require(np.isfinite(residual).all(), "Invalid forecast")
    absolute = abs(residual)
    primary = np.median(absolute[:, :, 1], axis=0)
    secondary = np.median(absolute[:, :, ::2], axis=(0, 2))

    def tenths_us(values):
        return ",".join(str(round(x*10000/48)) for x in values)

    return {prefix+"_rows": len(indices), prefix+"_primary": tenths_us(primary),
            prefix+"_secondary": tenths_us(secondary),
            prefix+"_residual_digest": sha256(np.rint(residual*1000/48).astype("<i8").tobytes()).hexdigest()}


class ForecastActions:
    def __init__(self, correction: JetCorrection, timing: DryTiming, meter: EnergyCrossing,
                 turbulence: TurbulenceActions, signature: JetSignature):
        self.correction, self.timing, self.meter = correction, timing, meter
        self.turbulence, self.signature = turbulence, signature

    def _times(self, scan):
        require(len(scan) == 3, "Missing dry crossings")
        return np.array([self.meter.frame(first, left, right) for _, first, _, left, right in scan])

    def _history(self, aim):
        targets = {}
        for grid in ("xa20", "re07", "re09", "xa22", "re12", "re13"):
            for row in capture(grid):
                if row[0] == aim and row[3] == 6:
                    targets[grid, row[1], row[2]] = self._times(row[7])
        for obs in self.turbulence.observations():
            if obs.aim_um == aim:
                target = targets.pop((obs.grid, obs.seed, obs.ramp_ms))
                yield Take(obs.grid, obs.seed, obs.ramp_ms, obs.margin, obs.signature, obs.wet, target)
        require(not targets, "Missing early observations")

    def _fresh(self, aim, seeds, ramps):
        pairs = set(product(seeds, ramps))
        for a, seed, ramp, bins, *scans in capture("re14-re15"):
            if a != aim or seed not in seeds:
                continue
            pairs.remove((seed, ramp))
            values = np.array(bins)
            require(values.shape == (6, 4) and np.shape(scans) == (3, 3, 5), "Incomplete attack")
            require(all(first <= coarse <= last and coarse % 48 == 0 and left <= 0 < right
                        for scan in scans for coarse, first, last, left, right in scan), "Invalid bracket")
            margin = min(point[1]-1-288 for scan in scans for point in scan)
            yield Take("fresh", seed, ramp, margin, self.signature.features(values[:, :2].copy(), 48),
                       values[:, 2:], self._times(scans[1]))
        require(not pairs, "Missing fresh attacks")

    def forecast_jet(self, *, aim_um: int, seeds: list, ramps_ms: list, training: list,
                     pool: list, signed: bool, penalty: float, balanced: bool):
        history = list(self._history(aim_um))
        require({t.seed for t in history}.isdisjoint(range(*seeds))
                and {t.ramp_ms for t in history}.isdisjoint(ramps_ms), "Reused fresh input")
        train = [t for t in history if t.grid in training]
        held = [t for t in history if t.grid in pool] + list(self._fresh(aim_um, range(*seeds), ramps_ms))
        require({t.ramp_ms for t in train}.isdisjoint(t.ramp_ms for t in held),
                "Overlapping training and evaluation ramps")
        require({t.seed for t in train}.isdisjoint(t.seed for t in held), "Overlapping seeds")
        # Sort by grid, ramp and seed for reproducible rotation and signed-error checks.
        train.sort(key=lambda t: (t.grid, t.ramp_ms, t.seed))
        held.sort(key=lambda t: (t.grid, t.ramp_ms, t.seed))
        takes = train+held
        split = len(train)
        ramps = np.array([t.ramp_ms for t in takes])
        signals = np.array([t.signature for t in takes])
        wet = np.array([t.wet for t in takes])
        rotated = signals[rotate(takes)]
        target = np.array([t.target for t in takes])
        observed = dict(training=split, margin_frames=min(t.margin for t in takes),
                        paired_error=np.max(abs(signals-wet)),
                        rotated_error=np.min(np.max(abs(rotated-wet), axis=(1, 2))))

        base, predictions = self.controls(aim_um, ramps, train, target[:split], balanced)
        fit = self.correction.fit(ramps[:split].copy(), signals[:split].copy(), target[:split]-base[:split],
                                  signed=signed, penalty=penalty)
        for key, inputs in (("candidate", signals), ("shuffled", rotated)):
            correction = self.correction.predict(fit, ramps[split:].copy(), inputs[split:].copy())
            require(correction.shape == base[split:].shape, "Missing onset correction")
            predictions[key] = base[split:] + correction
        fresh = [i for i, t in enumerate(held) if t.grid == "fresh"]
        observed.update(summarize("fresh", predictions, target[split:], fresh))
        if pool:
            observed.update(summarize("pool", predictions, target[split:], np.arange(len(held))))
        return observed

    def controls(self, aim_um, ramps, train, training_targets, balanced):
        """Reproduce the shared timing controls with training-only offsets."""
        split = len(train)
        calibration = dry_calibration(self.meter, aim_um)
        clocks = {r: self.timing.predict(*calibration, r) for r in set(ramps)}

        def clock(field):
            return np.array([getattr(clocks[r], field) for r in ramps])

        def centered(times):
            if not balanced:
                return times
            return times + self.timing.offset(np.array([t.seed for t in train]),
                                              training_targets.copy(), times[:split].copy())

        raw = clock("matched")
        base = centered(clock("affine"))
        predictions = dict(output=raw[split:], matched=centered(raw)[split:],
                           previous=clock("previous")[split:], unchanged=base[split:])
        return base, predictions
