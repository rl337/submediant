"""RE09. Interpolate direct and signed cross contributions to short-edge timing."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_hiss_study import HissMeasurement
from .luthier_lag_curve_study import XA20, interpolate
from .luthier_lag_curve_trial import compare_edges, compare_leads


class HissSolver:
    def shifts(self, training, ramp):
        curves = {'direct_frames':[], 'cross_frames':[]}
        for t in XA20['ramps_ms']:
            pair = [c for c in training if c['ramp_ms']==t]
            require([c['seed'] for c in pair]==XA20['seeds'], 'Incomplete paired shifts')
            for key, values in curves.items():
                values.append([median(col) for col in zip(*(c[key] for c in pair),strict=True)])
        return interpolate(curves['direct_frames'],ramp), interpolate(curves['cross_frames'],ramp)


class HissTrial:
    def __init__(self, measurement: HissMeasurement, solver: HissSolver):
        self.measurement, self.solver = measurement, solver

    def group(self, group, training, dry):
        cases = []
        for row in group['cases']:
            predicted = separate = row['previous']
            if group['channel']=='hiss' and row['edge_mm']==6:
                origin = dry[row['seed'],row['ramp_ms']]
                direct, cross = self.solver.shifts(training,row['ramp_ms'])
                separate = [a+b for a,b in zip(origin,direct,strict=True)]
                predicted = [a+b for a,b in zip(separate,cross,strict=True)]
            reductions = {key:[abs(a-t)-abs(b-t) for a,b,t in
                               zip(row[key],predicted,row['target'],strict=True)]
                          for key in ('previous','output')}
            cases.append(dict(row,separate=separate,candidate=predicted,reduction_frames=reductions))
        edges, leads = compare_edges(cases), compare_leads(cases)
        short = {k:median(abs(r[k][1]-r['target'][1]) for r in cases if r['edge_mm']==6)
                 for k in ('previous','separate','candidate')}
        improved = group['channel']=='dry' or short['candidate']<short['previous']
        return dict(group,cases=cases,edges=edges,leads=leads,short_frames=short,
                    passed=improved and leads['passed'] and all(e['passed'] for e in edges))

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'RE09 baseline mismatch')
        groups = []
        for group in before['groups']:
            aim = group['aim_um']
            training = [s for s in before['shifts'] if s['aim_um']==aim]
            dry = {(c['seed'],c['ramp_ms']):c['previous'] for g in before['groups']
                   if g['channel']=='dry' and g['aim_um']==aim for c in g['cases'] if c['edge_mm']==6}
            groups.append(self.group(group,training,dry))
        return dict(before,groups=groups,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.solver).__qualname__,
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
