"""Paired edge-hiss observations and forecasts on disjoint flute attacks."""
from itertools import product

import numpy as np
from scipy.interpolate import PchipInterpolator

from submediant.component_model import require
from submediant.wind_hiss import WindHiss

from .captures import capture
from .lag import FRAMES_PER_MS, LagActions, microseconds


OBSERVATIONS = {
    "interference_grid": ("anchors", "positive", "negative", "baseline_misses",
                          "baseline_error_units", "misses", "peak_error", "total_error",
                          "largest_milliframes", "low_milliframes", "high_milliframes"),
    "forecast_hiss": ("pairs", "sign_errors", "ties", "register_misses", "lead_us",
                      "matched_lead_us", "previous_us", "separate_us",
                      *(edge+"_"+metric for edge in ("near", "far")
                        for metric in ("us", "signed_us", "matched_us", "secondary_us",
                                       "matched_secondary_us", "gain_frames", "cost_frames"))),
}


class HissActions:
    def __init__(self, model: WindHiss, lag: LagActions):
        self.model = model
        self.lag = lag

    def _training(self):
        rows = capture("xa20")
        times, _, first, _ = self.lag.read_crossings(rows)
        residuals = capture("xa21")
        indices = [i for i, row in enumerate(rows) if row[3] == 6]
        separate = {}
        for i, row in zip(indices, residuals, strict=True):
            require(row[:3] == rows[i][:3] and row[3] == first[i, 1, 1], "Wrong dry anchor")
            separate[i] = [self.lag.crossings.frame(frame, left, right)
                           for _, frame, _, left, right in row[4]]
        return rows, times, separate, residuals

    def interference_grid(self, *, shift: int):
        require(shift in (0, 24), "Unknown energy grid")
        _, times, separate, residuals = self._training()
        grid = np.array([row[5+shift//24] for row in residuals])
        require(grid.shape == (20, 5, 4), "Incomplete power grid")
        dry, direct, cross, wet = grid.reshape(-1, 4).T
        baseline = dry+direct
        predicted = np.array([self.model.energy(a, b, c) for a, b, c in zip(dry, direct, cross)])
        error = abs(predicted-wet)
        maximum = np.max([abs(times[i, 2]-values) for i, values in separate.items()], axis=0)
        return dict(anchors=len(separate), positive=np.count_nonzero(cross > 0),
                    negative=np.count_nonzero(cross < 0),
                    baseline_misses=np.count_nonzero((baseline > .01) != (wet > .01)),
                    baseline_error_units=round(1e8*sum(abs(baseline-wet))),
                    misses=np.count_nonzero((predicted > .01) != (wet > .01)),
                    peak_error=np.max(error), total_error=sum(error),
                    largest_milliframes=round(maximum[1]*1000),
                    low_milliframes=round(maximum[0]*1000),
                    high_milliframes=round(maximum[2]*1000))

    def forecast_hiss(self, *, aim_um: int, hiss: bool):
        train, times, separate, _ = self._training()
        knots = tuple(sorted({row[2] for row in train}))
        held = [row for row in capture("re09") if row[0] == aim_um]
        seeds = sorted({row[1] for row in held})
        ramps = sorted({row[2] for row in held})
        require({row[1] for row in train}.isdisjoint(seeds) and set(knots).isdisjoint(ramps),
                "Training observations reused")
        require([tuple(row[1:4]) for row in held] == list(product(seeds, ramps, (6, 10))),
                "Missing paired observations")

        channel = 2 if hiss else 1
        forecasts = {}
        for mm in (6, 10):
            groups = [[i for i, row in enumerate(train) if row[0] == aim_um and row[2:4] == [ramp, mm]]
                      for ramp in knots]
            require(all([train[i][1] for i in group] == [17, 29] for group in groups),
                    "Unpaired training observations")
            for level in range(3):
                def matrix(values):
                    return tuple(tuple(values[i][level]/FRAMES_PER_MS for i in group) for group in groups)

                pressure = matrix(times[:, 0])
                output = matrix(times[:, channel])
                matched = PchipInterpolator(knots, np.median(output, axis=1), extrapolate=False)
                for ramp in ramps:
                    previous = self.lag.curves.predict_ms(knots, pressure, output, ramp)
                    independent = candidate = previous
                    if mm == 6 and hiss:
                        pair = self.model.predict_ms(knots, pressure, matrix(times[:, 1]),
                                                     matrix(separate), output, ramp)
                        independent, candidate = pair.separate_ms, pair.combined_ms
                    forecasts[mm, ramp, level] = matched(ramp), previous, independent, candidate

        # Target timing and register enter only after all forecasts are frozen.
        predicted = np.array([[forecasts[row[3], row[2], level] for level in range(3)] for row in held])
        target = self.lag.read_crossings(held)[0][:, channel]
        require(np.isfinite(predicted).all(), "Missing timing forecast")
        errors = (predicted*FRAMES_PER_MS-target[:, :, None]).reshape(-1, 2, 3, 4)
        peaks = np.array([row[9][channel-1] for row in held])
        require(np.all(peaks > 0), "Missing late peak")
        observed = target[::2, 1]-target[1::2, 1]
        lead = errors[:, 0, 1]-errors[:, 1, 1]
        wrong = (abs(observed) > 2) & ((observed+lead[:, 3])*observed <= 0)
        result = dict(pairs=len(observed), sign_errors=np.count_nonzero(wrong),
                      ties=np.count_nonzero(abs(observed) <= 2),
                      register_misses=np.count_nonzero(abs(np.log2(peaks/1310)) > .5),
                      lead_us=microseconds(np.median(abs(lead[:, 3]))),
                      matched_lead_us=microseconds(np.median(abs(lead[:, 0]))))
        for i, edge in enumerate(("near", "far")):
            primary = np.median(abs(errors[:, i, 1]), axis=0)
            second = np.median(abs(errors[:, i, ::2]), axis=(0, 1))
            if i == 0:
                result.update(previous_us=microseconds(primary[1]), separate_us=microseconds(primary[2]))
            result[edge+"_signed_us"] = ",".join(
                ":".join(str(microseconds(v)) for v in row) for row in errors[:, i, :, 3])
            result[edge+"_us"] = microseconds(primary[3])
            result[edge+"_matched_us"] = microseconds(primary[0])
            result[edge+"_secondary_us"] = microseconds(second[3])
            result[edge+"_matched_secondary_us"] = microseconds(second[0])
            result[edge+"_gain_frames"] = primary[0]-primary[3]
            result[edge+"_cost_frames"] = second[3]-second[0]
        return result
