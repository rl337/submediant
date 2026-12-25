"""RE12. Center each predictor with equal weight per development excitation."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_dry_onset_study import difference
from .luthier_dry_onset_trial import add
from .luthier_lag_curve_study import PROTOCOL
from .luthier_seed_clock_study import SeedClockMeasurement


class SeedClockSolver:
    def offset(self, training, key):
        seeds = sorted({r['seed'] for r in training})
        def center(rows):
            return [median(v) for v in zip(*rows,strict=True)]
        return center([center([difference(r['target'],r[key]) for r in training if r['seed']==seed])
                       for seed in seeds])


class SeedClockTrial:
    def __init__(self, measurement: SeedClockMeasurement, solver: SeedClockSolver):
        self.measurement, self.solver = measurement, solver

    def group(self, group):
        offsets = {k:self.solver.offset(group['training'],k) for k in ('output','affine')}
        cases = []
        for row in group['cases']:
            candidate = add(row['affine'],offsets['affine'])
            matched = add(row['output'],offsets['output'])
            error = list(map(abs,difference(candidate,row['target'])))
            controls = dict(row,matched=matched)
            gains = {k:difference(list(map(abs,difference(controls[k],row['target']))),error)
                     for k in ('previous','output','affine','matched')}
            cases.append(dict(controls,candidate=candidate,reduction_frames=gains))
        def errors(levels):
            return {k:median(abs(c[k][i]-c['target'][i]) for c in cases for i in levels)
                    for k in ('output','previous','affine','matched','candidate')}
        primary, secondary = errors([1]), errors([0,2])
        margin = PROTOCOL['margin_frames']
        passed = (primary['candidate'] < primary['previous'] and
                  primary['candidate'] <= PROTOCOL['frames_per_ms']*PROTOCOL['edge_limits_ms'][0] and
                  all(primary[k]-primary['candidate'] > margin and
                      secondary['candidate'] <= secondary[k]+margin for k in ('output','matched')))
        return dict(group,cases=cases,offsets=offsets,primary_frames=primary,
                    secondary_frames=secondary,passed=passed)

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'RE12 baseline mismatch')
        groups = [self.group(g) for g in before['groups']]
        return dict(before,groups=groups,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.solver).__qualname__,
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
