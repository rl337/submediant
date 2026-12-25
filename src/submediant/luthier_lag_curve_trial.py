"""RE07. Estimate level-dependent pressure and radiation lag by ramp duration."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_lag_curve_study import LagCurveMeasurement, PROTOCOL, interpolate


class LagCurveSolver:
    def predict(self, calibration, ramp_ms):
        pressure = interpolate([p['pressure'] for p in calibration],ramp_ms)
        lag = interpolate([p['lag'] for p in calibration],ramp_ms)
        return [a+b for a,b in zip(pressure,lag,strict=True)]


def compare_edges(rows):
    edges = []
    index = PROTOCOL['primary_index']
    margin = PROTOCOL['margin_frames']
    for mm,limit in zip((6,10),PROTOCOL['edge_limits_ms'],strict=True):
        selected = [r for r in rows if r['edge_mm']==mm]
        primary, secondary = {}, {}
        for key in ('output','candidate'):
            primary[key] = median(abs(r[key][index]-r['target'][index]) for r in selected)
            secondary[key] = median(abs(r[key][i]-r['target'][i]) for r in selected for i in (0,2))
        passed = (primary['output']-primary['candidate']>margin and
                  primary['candidate']<=limit*PROTOCOL['frames_per_ms'] and
                  secondary['candidate']<=secondary['output']+margin)
        edges.append(dict(edge_mm=mm, primary_frames=primary, secondary_frames=secondary,
                          register_misses=sum(r['register_miss'] for r in selected), passed=passed))
    return edges


def compare_leads(rows):
    leads = []
    i = PROTOCOL['primary_index']
    for near, far in zip(rows[::2],rows[1::2],strict=True):
        lead = {k:near[k][i]-far[k][i] for k in ('target','output','candidate')}
        tie = abs(lead['target'])<=PROTOCOL['margin_frames']
        leads.append(dict(seed=near['seed'], ramp_ms=near['ramp_ms'], frames=lead, tie=tie))
    errors, mistakes = {}, {}
    for k in ('output','candidate'):
        errors[k] = median(abs(r['frames'][k]-r['frames']['target']) for r in leads)
        mistakes[k] = sum(not r['tie'] and r['frames'][k]*r['frames']['target']<=0 for r in leads)
    ok = (errors['candidate']<=PROTOCOL['lead_limit_ms']*PROTOCOL['frames_per_ms'] and
          mistakes['candidate']<=mistakes['output'])
    return dict(pairs=leads, median_frames=errors, sign_errors=mistakes, passed=ok)


class LagCurveTrial:
    def __init__(self, measurement: LagCurveMeasurement, solver: LagCurveSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'RE07 baseline mismatch')
        groups = []
        for group in before['groups']:
            rows = []
            for case in group['cases']:
                training = group['calibration'][str(case['edge_mm'])]
                predicted = self.solver.predict(training,case['ramp_ms'])
                gain = [abs(a-t)-abs(b-t) for a,b,t in
                        zip(case['output'],predicted,case['target'],strict=True)]
                rows.append(dict(case,candidate=predicted,reduction_frames=gain))
            edges, leads = compare_edges(rows), compare_leads(rows)
            # Register predictions are shared by construction.
            ok = all(e['passed'] for e in edges) and leads['passed']
            groups.append(dict(group,cases=rows,edges=edges,leads=leads,passed=ok))
        return dict(before, groups=groups, implementation=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
