"""Observe pressure and sound crossings in pinned Pajupilli scalar captures.

Source, license, capture details and row schema: docs/inspiration/luthier2-lag.md.
The 48 kHz observations are in frames, with 5%, 10% and 20% RMS thresholds.
"""
from hashlib import sha256
import json
from math import expm1
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

from submediant.component_model import require
from submediant.wind_lag import EnergyCrossing, RampCurve


OBSERVATIONS = {
    "fractional_crossing": ("error", "rounded_error"),
    "compare_crossings": ("count", "matched", "coarse_error", "outside", "shift_us",
                          "near_range_us", "far_range_us", "phase_spread_us"),
    "paired_ramps": ("pairs", "near_us", "far_us", "lead_us", "direct_near_us", "direct_far_us",
                     "direct_lead_us", "near_gain", "far_gain", "secondary_cost", "sign_errors",
                     "register_misses", "near_errors_us", "far_errors_us"),
}

DIRECTORY = Path(__file__).resolve().parents[1]/"fixtures"/"wind"
FRAMES_PER_MS = 48


def read_capture(name, digest):
    raw = (DIRECTORY/(name+"-pajupilli.json")).read_bytes()
    require(sha256(raw).hexdigest() == digest, "Changed onset capture")
    return json.loads(raw)


def calibration():
    return read_capture("xa20", "e1289628a0d6701cd357834a3f74ac5b2741dda399378df15ea99bfe0d156a93")


def microseconds(frames):
    return round(1000*float(frames)/FRAMES_PER_MS)


class LagActions:
    def __init__(self, crossings: EnergyCrossing, curves: RampCurve):
        self.crossings = crossings
        self.curves = curves

    def fractional_crossing(self, *, fraction: float, slope: float):
        left = expm1(-slope*fraction)
        right = expm1(slope*(1-fraction))
        observed = self.crossings.frame(1, left, right)
        return dict(error=abs(observed-fraction), rounded_error=abs(round(observed)-fraction))

    def _read(self, rows):
        # Arrays indexed by take, channel (pressure, dry, hiss) and threshold.
        require(all(row[4] == 0 and row[5] > 0 for row in rows), "Unpaired noise control")
        data = np.array([row[6:9] for row in rows])
        require(data.shape == (len(rows), 3, 3, 5), "Missing channels or thresholds")
        coarse, first, last, left, right = np.moveaxis(data, -1, 0)
        require(np.all((coarse % FRAMES_PER_MS == 0) & (first <= coarse) & (coarse <= last)),
                "Invalid phase range")
        times = np.empty_like(first)
        for i in np.ndindex(first.shape):
            times[i] = self.crossings.frame(int(first[i]), left[i], right[i])
        require(np.isfinite(times).all(), "Missing crossing")
        return times, coarse, first, last

    def compare_crossings(self):
        rows = calibration()
        times, coarse, first, last = self._read(rows)
        indices = {tuple(row[:4]): i for i, row in enumerate(rows)}
        old = read_capture("re04", "51ea3fe6883dbe9f76b08a260bf005202c9c9068489f3f7787cd84197a7646ed")
        matched = 0
        for hiss, aim, seed, ramp, edge, _, onset, _, _, late, *_ in old:
            readings = coarse[indices[aim, seed, ramp, edge], :, 1]
            if readings[0] == late*FRAMES_PER_MS and readings[2 if hiss else 1] == onset*FRAMES_PER_MS:
                matched += 1
        spread = np.ptp(times[:, 1]-times[:, 0], axis=1)
        edges = np.array([row[3] for row in rows])
        return dict(count=times.size, matched=matched, coarse_error=np.sum(coarse-first),
                    outside=np.count_nonzero((times < first-1) | (times > first)),
                    shift_us=microseconds(np.max(abs(times[:, 2]-times[:, 1]))),
                    near_range_us=microseconds(max(spread[edges == 6])),
                    far_range_us=microseconds(max(spread[edges == 10])),
                    phase_spread_us=microseconds(np.max((last-first)[:, 0, 1])))

    def paired_ramps(self, *, aim_um: int, hiss: bool, register_hz: float):
        def subset(rows):
            return [row for row in rows if row[0] == aim_um]

        train = subset(calibration())
        test = subset(read_capture("re07", "756a514311d58a51ab69514b822479419fd98c8eb040cb6d4f1273f9cdf76e65"))
        channel = 2 if hiss else 1
        require(set(r[1] for r in train).isdisjoint(r[1] for r in test), "Overlapping seeds")
        knots = tuple(sorted(set(r[2] for r in train)))
        queries = sorted(set(r[2] for r in test))
        require(set(queries).isdisjoint(knots), "Overlapping ramps")
        times = self._read(train)[0]/FRAMES_PER_MS
        estimates, direct = {}, {}
        for mm in (6, 10):
            groups = [[i for i, row in enumerate(train) if row[2:4] == [ramp, mm]] for ramp in knots]
            pairs = times[np.asarray(groups)]
            for level in range(3):
                pressure = tuple(map(tuple, pairs[:, :, 0, level]))
                output = tuple(map(tuple, pairs[:, :, channel, level]))
                comparator = PchipInterpolator(knots, np.median(output, axis=1), extrapolate=False)
                for ramp in queries:
                    estimates[mm, ramp, level] = self.curves.predict_ms(knots, pressure, output, ramp)
                    direct[mm, ramp, level] = comparator(ramp)

        # Score only after prediction. Both edges must refer to the same unseen breath.
        require(all(a[:3] == b[:3] and (a[3], b[3]) == (6, 10)
                    for a, b in zip(test[::2], test[1::2], strict=True)), "Unmatched edges")
        target = self._read(test)[0][:, channel]

        def errors(predictions):
            values = np.array([[predictions[r[3], r[2], level] for level in range(3)] for r in test])
            require(np.isfinite(values).all(), "Missing forecast")
            return (values*FRAMES_PER_MS-target).reshape(-1, 2, 3)

        a, b = errors(direct), errors(estimates)
        primary = np.median(abs(b[:, :, 1]), axis=0)
        baseline = np.median(abs(a[:, :, 1]), axis=0)

        def secondary(e):
            return np.median(abs(e[:, :, ::2]), axis=(0, 2))

        def lead(e):
            return e[:, 0, 1]-e[:, 1, 1]

        reference = lead(target.reshape(-1, 2, 3))
        wrong = (abs(reference) > 2) & ((reference+lead(b))*reference <= 0)
        peaks = np.asarray([r[9][channel-1] for r in test])
        require(np.all(peaks > 0), "Missing register")
        return dict(pairs=len(b), near_us=microseconds(primary[0]), far_us=microseconds(primary[1]),
                    lead_us=microseconds(np.median(abs(lead(b)))),
                    direct_near_us=microseconds(baseline[0]), direct_far_us=microseconds(baseline[1]),
                    direct_lead_us=microseconds(np.median(abs(lead(a)))),
                    near_gain=baseline[0]-primary[0], far_gain=baseline[1]-primary[1],
                    secondary_cost=max(secondary(b)-secondary(a)),
                    sign_errors=np.count_nonzero(wrong),
                    register_misses=np.count_nonzero(abs(np.log2(peaks/register_hz)) > .5),
                    near_errors_us=",".join(str(microseconds(x)) for x in b[:, 0, 1]),
                    far_errors_us=",".join(str(microseconds(x)) for x in b[:, 1, 1]))
