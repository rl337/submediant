"""RE14 and RE15. Fit only on training rows and never expose target fields to prediction."""
from hashlib import sha256
import json
from math import log, sqrt
from pathlib import Path
from statistics import fmean, linear_regression, median

import numpy as np

from .component_model import require
from .luthier_dry_onset_study import difference
from .luthier_dry_onset_trial import add
from .luthier_jet_forecast_study import JetForecastMeasurement, PROTOCOL, RE07


def features(study, jet):
    rms = sqrt(fmean(v*v for v in jet[1::2]))
    require(rms>0, 'Missing jet energy')
    if study=='RE14':
        return [log(rms)]
    return [mean/rms for mean in jet[::2]]


class JetForecastSolver:
    def fit(self, study, training):
        ramp = np.array([r['ramp_ms'] for r in training])
        raw = np.array([features(study,r['jet_m_s']) for r in training])
        design = raw.copy()
        errors = np.array([difference(r['target'],r['unchanged']) for r in training])
        for ms in np.unique(ramp):
            mask = ramp==ms
            design[mask] -= design[mask].mean(axis=0)
            errors[mask] -= errors[mask].mean(axis=0)
        gram = design.T@design
        if study=='RE14':
            trend = linear_regression([log(v) for v in ramp],raw[:,0].tolist())
            center, slope = [trend.intercept], trend.slope
        else:
            gram += np.eye(len(gram))*PROTOCOL[study]['ridge']
            center, slope = raw.mean(axis=0).tolist(), 0.
        weights = np.linalg.solve(gram,design.T@errors)
        return dict(study=study,center=center,log_ramp_slope=slope,weights=weights.tolist())

    def predict(self, model, ramp_ms, jet):
        values = features(model['study'],jet)
        offset = model['log_ramp_slope']*log(ramp_ms)
        centered = [x-m-offset for x,m in zip(values,model['center'],strict=True)]
        return [sum(x*w for x,w in zip(centered,col,strict=True))
                for col in zip(*model['weights'],strict=True)]


def score(study, rows):
    def errors(levels):
        return {k:median(abs(c[k][i]-c['target'][i]) for c in rows for i in levels)
                for k in ('output','matched','previous','unchanged','shuffled','candidate')}
    primary, secondary = errors([1]), errors([0,2])
    margin = RE07['margin_frames']
    checks = dict(output=primary['output']-primary['candidate']>margin,
                  previous=primary['candidate']<primary['previous'],
                  limit=primary['candidate']<=RE07['frames_per_ms']*RE07['edge_limits_ms'][0],
                  secondary=secondary['candidate']<=secondary['output']+margin)
    extra = margin if study=='RE14' else 0
    for key in ('unchanged','shuffled'):
        checks[key] = primary[key]-primary['candidate']>extra
    if study=='RE14':
        checks.update(matched=primary['matched']-primary['candidate']>margin,
                      matched_secondary=secondary['candidate']<=secondary['matched']+margin,
                      unchanged_secondary=secondary['candidate']<=secondary['unchanged']+margin)
    return dict(count=len(rows),primary_frames=primary,secondary_frames=secondary,
                checks=checks,passed=all(checks.values()))


class JetForecastTrial:
    def __init__(self, measurement: JetForecastMeasurement, solver: JetForecastSolver):
        self.measurement, self.solver = measurement, solver

    def group(self, group):
        study = group['study']
        fit = self.solver.fit(study,group['training'])
        cases = []
        for row in group['cases']:
            predictions = {k:add(row['unchanged'],self.solver.predict(fit,row['ramp_ms'],row[source]))
                           for k,source in (('candidate','jet_m_s'),('shuffled','shuffled_m_s'))}
            combined = dict(row,**predictions)
            def absolute(key):
                return list(map(abs,difference(combined[key],row['target'])))
            gains = {k:difference(absolute(k),absolute('candidate'))
                     for k in ('output','previous','matched','unchanged','shuffled')}
            cases.append(dict(combined,reduction_frames=gains))
        scores = dict(fresh=score(study,[c for c in cases if c['grid']==study]))
        if study=='RE15':
            scores['pooled'] = score(study,cases)
        return dict(group,cases=cases,fit=fit,scores=scores,passed=all(s['passed'] for s in scores.values()))

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'Jet forecast baseline mismatch')
        groups = [self.group(g) for g in before['groups']]
        verdicts = {k:'verified' if all(g['passed'] for g in groups if g['study']==k)
                    else 'refuted' for k in ('RE14','RE15')}
        return dict(before,groups=groups,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.solver).__qualname__,verdicts=verdicts,
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
