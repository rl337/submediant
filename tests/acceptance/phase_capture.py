"""Pair local flute projections with direct wet fits and separate dry onset scans."""
from dataclasses import dataclass, replace
from itertools import product

import numpy as np

from submediant.component_model import require
from submediant.wind_acoustics import JetQuadrature
from submediant.wind_turbulence import JetSignature

from .captures import capture
from .forecast import ForecastActions, Take, rotate


@dataclass(frozen=True)
class PhaseObservation:
    take: Take
    mode: np.ndarray
    paired_error: float
    rotated_error: float


def _fresh_grid(history):
    seeds = {t.seed for t in history}
    ramps = {t.ramp_ms for t in history}
    expected = {}
    for grid, first, durations in (
        ("re18", 1301, (18.25, 26.25, 34.25, 42.25, 50.25)),
        ("re19", 1401, (16.75, 24.75, 32.75, 40.75, 48.75, 56.75)),
    ):
        group = range(first, first+64)
        require(seeds.isdisjoint(group) and ramps.isdisjoint(durations), "Reused attack")
        expected.update(dict.fromkeys(product(group, durations), grid))
        seeds.update(group)
        ramps.update(durations)
    return expected


class PhaseCapture:
    def __init__(self, forecast: ForecastActions, signature: JetSignature, meter: JetQuadrature):
        self.forecast, self.signature, self.meter = forecast, signature, meter

    def _history(self, aim):
        yield from self.forecast._history(aim)
        for grid, first, ramps in (
            ("re14", 1101, (18.5, 26.5, 34.5, 42.5, 50.5)),
            ("re15", 1201, (16.5, 24.5, 32.5, 40.5, 48.5, 56.5)),
        ):
            for take in self.forecast._fresh(aim, range(first, first+64), ramps):
                yield replace(take, grid=grid)

    def _dry(self, scans):
        require(np.shape(scans) == (3, 3, 5) and np.isfinite(scans).all(),
                "Incomplete pressure, dry and wet crossings")
        require(all(first <= coarse <= last and coarse % 48 == 0 and left <= 0 < right
                    for scan in scans for coarse, first, last, left, right in scan),
                "Invalid onset bracket")
        margin = min(point[1]-1-288 for scan in scans for point in scan)
        require(margin > 0, "Jet prefix reaches onset")
        return self.forecast._times(scans[1]), margin

    def observations(self, aim_um: int) -> tuple[PhaseObservation, ...]:
        require(aim_um in (0, 100), "Missing jet aim")
        prior = {(t.seed, t.ramp_ms): t for t in self._history(aim_um)}
        require(len(prior) == 1061, "Incomplete historical attacks")
        historical = sorted(prior.values(), key=lambda t: (t.grid, t.ramp_ms, t.seed))
        shuffled = np.array([t.signature for t in historical])[rotate(historical)]
        wet_signatures = np.array([t.wet for t in historical])
        require(np.min(np.max(abs(shuffled-wet_signatures), axis=(1, 2))) > 1e-6,
                "Unresolved historical rotation")
        fresh = _fresh_grid(prior.values())
        rows = []
        for aim, seed, ramp, bins, direct, *scans in capture("re18-re19"):
            if aim != aim_um:
                continue
            key = seed, ramp
            require(key in prior or key in fresh, "Unpaired jet attack")
            windows, wet = np.asarray(bins), np.asarray(direct)
            require(windows.shape == (6, 4) and wet.shape == (2,) and
                    np.isfinite(windows).all() and np.isfinite(wet).all(), "Invalid jet observations")
            signature = self.signature.features(windows[:, :2].copy(), 48)
            require(signature.shape == (6, 2) and np.isfinite(signature).all(), "Invalid jet signature")
            if key in prior:
                old = prior.pop(key)
                require(not scans and old.margin > 0 and np.array_equal(old.signature, signature)
                        and np.max(abs(signature-old.wet)) <= 1e-10, "Historical jet mismatch")
                take = replace(old, wet=wet)
            else:
                target, margin = self._dry(scans)
                take = Take(fresh.pop(key), seed, ramp, margin, signature, wet, target)
            require(take.target.shape == (3,) and np.isfinite(take.target).all(), "Invalid dry onset")
            pair = self.meter.resolve(windows[:, 2:].copy(), 48, 48000, 1310)
            require(np.shape(pair) == (2,) and np.isfinite(pair).all(), "Invalid quadrature")
            rms = np.sqrt(np.mean(signature[:, 1]**2))
            require(np.isfinite(rms) and rms > 0, "Missing jet energy")
            rows.append((take, np.array([*pair, rms])))
        require(not prior and not fresh, "Incomplete jet attacks")
        rows.sort(key=lambda row: (row[0].grid, row[0].ramp_ms, row[0].seed))
        takes, modes = zip(*rows)
        coefficients = np.array(modes)[:, :2]
        targets = np.array([t.wet for t in takes])
        paired = np.max(abs(coefficients-targets), axis=1)
        rotated = np.max(abs(coefficients[rotate(takes)]-targets), axis=1)
        require(np.max(paired) <= 1e-10, "Quadrature mismatch")
        require(np.min(rotated) > 1e-6, "Unresolved rotated excitation")
        return tuple(PhaseObservation(t, m, float(p), float(r))
                     for t, m, p, r in zip(takes, modes, paired, rotated, strict=True))
