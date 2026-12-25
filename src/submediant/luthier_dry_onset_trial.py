"""XA22. Affine pressure and lag prediction from calibration medians alone."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import linear_regression, median

from .component_model import require
from .luthier_dry_onset_study import DryOnsetMeasurement, difference
from .luthier_lag_curve_study import PROTOCOL


def add(a, b):
    return [x+y for x,y in zip(a,b,strict=True)]


class DryOnsetSolver:
    def predict(self, curve, ramp):
        knots = [p['ramp_ms'] for p in curve]
        require(min(knots) <= ramp <= max(knots), 'Outside ramp support')
        def fit(key):
            lines = [linear_regression(knots, y) for y in zip(*(p[key] for p in curve),strict=True)]
            return [line.intercept + ramp*line.slope for line in lines]
        return fit('pressure'), fit('lag')


class DryOnsetTrial:
    def __init__(self, measurement: DryOnsetMeasurement, solver: DryOnsetSolver):
        self.measurement, self.solver = measurement, solver

    def group(self, group):
        cases = []
        for row in group['cases']:
            pressure, lag = self.solver.predict(group['calibration'], row['ramp_ms'])
            candidate = add(pressure, lag)
            diagnostic = add(row['pressure'], lag)
            error = difference(candidate, row['target'])
            reductions = {k: difference(list(map(abs,difference(row[k],row['target']))),
                                        list(map(abs,error))) for k in ('previous','output')}
            cases.append(dict(row, candidate=candidate, observed_pressure_control=diagnostic,
                              candidate_error=error, reduction_frames=reductions,
                              new_pressure_error=difference(pressure,row['pressure']),
                              new_lag_error=difference(lag,row['lag'])))
        def errors(levels):
            return {k: median(abs(c[k][i]-c['target'][i]) for c in cases for i in levels)
                    for k in ('output','previous','candidate','observed_pressure_control')}
        primary, secondary = errors([1]), errors([0,2])
        margin = PROTOCOL['margin_frames']
        passed = (primary['output']-primary['candidate'] > margin and
                  primary['candidate'] < primary['previous'] and
                  primary['candidate'] <= PROTOCOL['frames_per_ms']*PROTOCOL['edge_limits_ms'][0] and
                  secondary['candidate'] <= secondary['output']+margin)
        return dict(group, cases=cases, primary_frames=primary, secondary_frames=secondary,
                    passed=passed)

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw) == before, 'XA22 baseline mismatch')
        groups = [self.group(g) for g in before['groups']]
        return dict(before, groups=groups, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.solver).__qualname__,
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
