"""Compare fixed jet prefixes with independent runs and later crossing brackets."""
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from submediant.component_model import require
from submediant.wind_turbulence import JetSignature
from .captures import capture


OBSERVATIONS = {
    "compare_prefixes": ("pairs", "conditions", "groups", "pressure_frame", "dry_frame",
                         "wet_frame", "margin", "max_error", "min_shuffled", "min_gain", "total_gain"),
}


@dataclass(frozen=True)
class Prefix:
    grid: str
    aim_um: int
    seed: int
    ramp_ms: float
    first_left: tuple[int, int, int]
    signature: np.ndarray
    wet: np.ndarray

    @property
    def margin(self):
        return min(self.first_left)-288


class TurbulenceActions:
    def __init__(self, signature: JetSignature):
        self.signature = signature

    def observations(self):
        controls = ((grid, row) for grid in ("xa20", "re07", "re09", "xa22", "re12", "re13")
                    for row in capture(grid) if row[3] == 6)
        paired = []
        for (grid, row), (aim, seed, ramp, *windows) in zip(controls, capture("xa23"), strict=True):
            require(row[:3] == [aim, seed, ramp], "Mismatched turbulence and onset observations")
            brackets = np.asarray(row[6:9])
            require(brackets.shape == (3, 3, 5), "Incomplete pressure or sound observations")
            left = tuple(int(x)-1 for x in brackets[:, :, 1].min(axis=1))
            require(min(left) > 288, "Jet prefix reaches an onset bracket")
            bins = np.asarray(windows)
            require(bins.shape == (6, 4) and np.isfinite(bins).all(), "Invalid velocity observations")
            # Give the provider only dry moments, never the independent target or timing.
            measured = self.signature.features(bins[:, :2].copy(), 48)
            require(measured.shape == (6, 2) and np.isfinite(measured).all(), "Invalid signature")
            paired.append(Prefix(grid, aim, seed, ramp, left, measured, bins[:, 2:]))
        return paired

    def compare_prefixes(self):
        rows = self.observations()
        groups = defaultdict(list)
        for row in rows:
            groups[row.grid, row.aim_um, row.ramp_ms].append(row)
        gains = defaultdict(float)
        errors, shuffled = [], []
        for (grid, aim, _), group in groups.items():
            require(len({r.seed for r in group}) == len(group) > 1, "Expected multiple distinct seeds")
            dry = np.stack([r.signature for r in group])
            wet = np.stack([r.wet for r in group])

            def error(values):
                return np.max(abs(values-wet), axis=(1, 2))

            matched = error(dry)
            errors.extend(matched)
            shuffled.extend(error(np.roll(dry, -1, axis=0)))
            gains[grid, aim] += float(sum(error(dry.mean(axis=0))-matched))
        pressure, dry, wet = np.min([r.first_left for r in rows], axis=0)
        return dict(pairs=len(rows), conditions=len(groups), groups=len(gains),
                    pressure_frame=pressure, dry_frame=dry, wet_frame=wet,
                    margin=min(r.margin for r in rows), max_error=max(errors),
                    min_shuffled=min(shuffled), min_gain=min(gains.values()), total_gain=sum(gains.values()))
