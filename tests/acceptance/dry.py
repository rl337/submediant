"""Compare dry attack forecasts on pinned Pajupilli observations at 48 kHz."""
from hashlib import sha256
from itertools import product

import numpy as np

from submediant.component_model import require
from submediant.wind_dry import DryTiming
from submediant.wind_lag import EnergyCrossing
from .captures import capture


def _crossings(meter, scan):
    require(len(scan) == 3, "Missing threshold")
    return [meter.frame(first, left, right) for _, first, _, left, right in scan]


def dry_calibration(meter: EnergyCrossing, aim_um: int):
    """Return two paired pressure and dry output readings per ramp in frames."""
    rows = {(r[2], r[1]): r for r in capture("xa20") if r[0] == aim_um and r[3] == 6}
    ramps = (8, 18, 32, 46, 60)
    require(len(rows) == 10, "Missing calibration pair")

    def channel(i):
        return np.array([[_crossings(meter, rows[ramp, seed][i]) for seed in (17, 29)]
                         for ramp in ramps])

    return ramps, channel(6), channel(7)


OBSERVATIONS = {
    "dry_attacks": ("attacks", "seeds", "training_seeds", "correction_milliframes",
                    "control_milliframes", "gain_frames", "matched_gain_frames",
                    "secondary_cost", "matched_secondary_cost", "previous_gain_frames",
                    "errors_sha256", "controls_sha256", "pressure_sha256", "lag_sha256",
                    *(name+level for name in ("direct", "previous", "affine", "matched",
                                               "candidate", "diagnostic")
                      for level in ("_primary", "_secondary"))),
}


def _rows(grids, aim_um):
    seeds, ramps, selected = set(), set(), []
    for grid in grids:
        rows = capture(grid)
        keys = [tuple(row[:4]) for row in rows]
        ids, durations = {r[1] for r in rows}, {r[2] for r in rows}
        expected = set(product((0, 100), ids, durations, (6, 10)))
        require(len(keys) == len(expected) and set(keys) == expected, "Incomplete paired capture")
        require(ids.isdisjoint(seeds) and durations.isdisjoint(ramps), "Reused attacks")
        seeds.update(ids)
        ramps.update(durations)
        for row in rows:
            require(row[4] == 0 and row[5] > 0 and min(row[9]) > 0, "Unmatched or silent attack")
            if row[0] == aim_um and row[3] == 6:
                selected.append(row)
    return selected, seeds, ramps


def _signature(errors):
    """Pin all signed residuals, in capture order, at one thousandth of a frame."""
    require(np.isfinite(errors).all(), "Nonfinite timing error")
    return sha256(np.rint(errors*1000).astype("<i8").tobytes()).hexdigest()


class DryActions:
    def __init__(self, timing: DryTiming, meter: EnergyCrossing):
        self.timing = timing
        self.meter = meter

    def dry_attacks(self, *, aim_um: int, validation: list, development: list):
        points = dry_calibration(self.meter, aim_um)
        training, train_ids, train_ramps = _rows(development, aim_um)
        held, test_ids, test_ramps = _rows(validation, aim_um)
        require(held and train_ids.isdisjoint(test_ids) and train_ramps.isdisjoint(test_ramps)
                and {17, 29}.isdisjoint(train_ids | test_ids)
                and set(points[0]).isdisjoint(train_ramps | test_ramps), "Reused calibration")

        # Cache by commanded duration alone. Crossings of the held takes are
        # observed only after prediction and the two independent offsets.
        clocks = {r: self.timing.predict(*points, r) for r in sorted(train_ramps | test_ramps)}

        def forecast(rows, field):
            return np.array([getattr(clocks[row[2]], field) for row in rows])

        def measure(rows, channel):
            return np.array([_crossings(self.meter, row[channel]) for row in rows])

        def correction(field):
            if not training:
                return np.zeros(3)
            return self.timing.offset([row[1] for row in training], measure(training, 7),
                                      forecast(training, field))

        shift, baseline = correction("affine"), correction("matched")
        affine, direct = forecast(held, "affine"), forecast(held, "matched")
        estimates = dict(affine=affine, direct=direct, previous=forecast(held, "previous"),
                         matched=direct+baseline, candidate=affine+shift)
        pressure, target = measure(held, 6), measure(held, 7)
        lag = forecast(held, "lag")
        estimates["diagnostic"] = pressure+lag
        result = dict(attacks=len(held), seeds=len(test_ids), training_seeds=len(train_ids),
                      correction_milliframes=round(shift[1]*1000),
                      control_milliframes=round(baseline[1]*1000),
                      errors_sha256=_signature(estimates["candidate"]-target),
                      pressure_sha256=_signature(forecast(held, "pressure")-pressure),
                      lag_sha256=_signature(lag-(target-pressure)))
        controls = ("affine", "direct", "matched", "previous") if training else (
            "diagnostic", "direct", "previous")
        result["controls_sha256"] = _signature(np.stack([estimates[k]-target for k in controls]))
        primary, secondary = {}, {}
        for name, estimate in estimates.items():
            errors = abs(estimate-target)
            primary[name] = np.median(errors[:, 1])
            secondary[name] = np.median(errors[:, ::2])
            # Tenths of a microsecond for comparison with the published tables.
            result[name+"_primary"] = round(primary[name]*10000/48)
            result[name+"_secondary"] = round(secondary[name]*10000/48)
        return dict(result, gain_frames=primary["direct"]-primary["candidate"],
                    previous_gain_frames=primary["previous"]-primary["candidate"],
                    matched_gain_frames=primary["matched"]-primary["candidate"],
                    secondary_cost=secondary["candidate"]-secondary["direct"],
                    matched_secondary_cost=secondary["candidate"]-secondary["matched"])
