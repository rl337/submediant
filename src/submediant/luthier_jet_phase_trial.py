"""RE18 and RE19. Change the jet feature only, preserving dry comparator families."""
from hashlib import sha256
import json
from math import hypot, log
from pathlib import Path
from statistics import linear_regression, median

import numpy as np

from .component_model import require
from .luthier_dry_onset_study import difference
from .luthier_dry_onset_trial import add
from .luthier_jet_forecast_trial import score
from .luthier_jet_phase_study import JetPhaseMeasurement, PROTOCOL


def features(study, mode):
    cosine,sine,rms = mode
    if study=='RE18':
        return [log(hypot(cosine,sine))]
    require(study=='RE19','Unsupported jet predictor')
    return [cosine/rms,sine/rms]


class JetPhaseSolver:
    def fit(self, study, training):
        ramp = np.array([r['ramp_ms'] for r in training])
        x = np.array([features(study,r['mode_m_s']) for r in training])
        y = np.array([difference(r['target'],r['unchanged']) for r in training])
        if study=='RE18':
            trend = linear_regression([log(t) for t in ramp],x[:,0].tolist())
            center, slope, ridge = [trend.intercept],trend.slope,0.
        else:
            center, slope = x.mean(axis=0).tolist(),0.
            ridge = PROTOCOL['original']['RE15']['ridge']
        for t in np.unique(ramp):
            mask = ramp==t
            x[mask] -= x[mask].mean(axis=0)
            y[mask] -= y[mask].mean(axis=0)
        weights = np.linalg.solve(x.T@x+ridge*np.eye(x.shape[1]),x.T@y)
        return dict(study=study,center=center,slope=slope,weights=weights.tolist())

    def predict(self, fit, ramp, mode):
        x = np.array(features(fit['study'],mode))-fit['center']-fit['slope']*log(ramp)
        return (x@fit['weights']).tolist()


def evaluate(study, rows):
    result = score(PROTOCOL[study]['prior'],rows)
    incumbent = median(abs(r['incumbent'][1]-r['target'][1]) for r in rows)
    result['primary_frames']['incumbent'] = incumbent
    result['checks']['incumbent'] = result['primary_frames']['candidate']<incumbent
    result['passed'] = all(result['checks'].values())
    return result


class JetPhaseTrial:
    def __init__(self, measurement: JetPhaseMeasurement, solver: JetPhaseSolver):
        self.measurement, self.solver = measurement, solver

    def group(self, group):
        study = group['study']
        fit = self.solver.fit(study,group['training'])
        cases = []
        for row in group['cases']:
            predictions = {k:add(row['unchanged'],self.solver.predict(fit,row['ramp_ms'],row[source]))
                           for k,source in (('candidate','mode_m_s'),('shuffled','shuffled_mode_m_s'))}
            result = dict(row,**predictions)
            def absolute(key):
                return list(map(abs,difference(result[key],row['target'])))
            gains = {k:difference(absolute(k),absolute('candidate'))
                     for k in ('output','previous','matched','unchanged','shuffled','incumbent')}
            cases.append(dict(result,reduction_frames=gains))
        scores = dict(fresh=evaluate(study,[c for c in cases if c['grid']==study]))
        if study=='RE19':
            scores['pooled'] = evaluate(study,cases)
        return dict(group,cases=cases,fit=fit,scores=scores,passed=all(s['passed'] for s in scores.values()))

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'Jet phase baseline mismatch')
        groups = [self.group(g) for g in before['groups']]
        verdicts = {k:'verified' if all(g['passed'] for g in groups if g['study']==k)
                    else 'refuted' for k in ('RE18','RE19')}
        return dict(before,groups=groups,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.solver).__qualname__,verdicts=verdicts)
