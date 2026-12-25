"""RE14 and RE15. Freeze dry timing clocks and audit independent early inputs."""
from hashlib import sha256
from itertools import product
import json
from math import isfinite
from pathlib import Path

from .component_model import require
from .luthier_dry_onset_trial import DryOnsetSolver, add
from .luthier_lag_curve_study import PROTOCOL as RE07, calibrate, interpolate
from .luthier_lag_curve_trial import LagCurveSolver
from .luthier_lag_trial import LagMeter
from .luthier_seed_clock_trial import SeedClockSolver
from .luthier_turbulence_study import (PROTOCOL as XA23, error, references, xa20, re07,
                                       re09, xa22, re12, re13)
from .luthier_turbulence_trial import TurbulenceTrial

REFERENCE = 'd3b8a8063a398fde0d3a7ff08c66f5032235da9f4eb0416312706b7b3a55ca50'
GRIDS = (xa20, re07, re09, xa22, re12, re13)
PROTOCOL = dict(
    id='RE14-RE15-v1', prefix=XA23, scoring=RE07,
    RE14=dict(seeds=list(range(1101,1165)), ramps_ms=[18.5,26.5,34.5,42.5,50.5],
              training=['RE07','RE09','XA22'],
              hypothesis='Log jet RMS predicts the remaining seed-balanced timing error.',
              rule='Retain RE12 gates. Beat unchanged and shuffled by over two frames. '
                   'Guard secondary regression against unchanged within two frames.'),
    RE15=dict(seeds=list(range(1201,1265)), ramps_ms=[16.5,24.5,32.5,40.5,48.5,56.5],
              training=['XA20','RE07','RE09'], pooled=['XA22','RE12','RE13'], ridge=1.,
              hypothesis='Signed normalized jet means improve affine dry timing.',
              rule='Retain RE13 gates on fresh and pooled rows. Beat unchanged and shuffled.'))


def fresh(meter, prefix):
    raw = Path(__file__).with_name('data').joinpath('luthier','re14-re15-pajupilli.json').read_bytes()
    require(sha256(raw).hexdigest() == REFERENCE, 'Jet forecast fixture mismatch')
    keys = ((study, aim, seed, ramp) for study in ('RE14','RE15')
            for aim,ramp,seed in product((0,100), PROTOCOL[study]['ramps_ms'], PROTOCOL[study]['seeds']))
    width = XA23['window_frames']
    for key, row in zip(keys, json.loads(raw), strict=True):
        aim,seed,ramp,bins,*scans = row
        require((aim,seed,ramp) == key[1:], 'Jet forecast grid mismatch')
        require(len(bins)*width == XA23['cutoff_frames'] and all(
            len(b)==4 and all(map(isfinite,b)) and b[1]>=0 and b[3]>=0 for b in bins),
            'Invalid jet bins')
        signature = prefix.signature([b[:2] for b in bins])
        wet = [v for b in bins for v in b[2:]]
        require(error(signature,wet) <= XA23['max_error_m_s'], 'Unmatched jet prefix')
        targets = {}
        margin = []
        for name,scan in zip(('pressure','dry','hiss'), scans, strict=True):
            times = []
            for _,(coarse,first,last,left,right) in zip(RE07['levels_percent'],scan,strict=True):
                require(first<=coarse<=last and coarse%width==0 and left<=0<right,
                        'Invalid onset bracket')
                margin.append(first-1-XA23['cutoff_frames'])
                times.append(meter.crossing(first,left,right))
            targets[name] = times
        require(min(margin)>0, 'Jet prefix includes onset')
        yield key, dict(signature=signature, wet=wet, target=targets['dry'], margin=min(margin))


class JetForecastMeasurement:
    def __init__(self, turbulence: TurbulenceTrial, meter: LagMeter, previous: LagCurveSolver,
                 affine: DryOnsetSolver, centered: SeedClockSolver):
        self.turbulence, self.meter = turbulence, meter
        self.previous, self.affine, self.centered = previous, affine, centered

    def baseline(self):
        evidence = self.turbulence.measurement.baseline()
        prerequisite = self.turbulence.compare(json.dumps(evidence).encode())
        require(prerequisite['verdict']=='verified', 'Inconclusive. XA23 failed')
        archive = {(g['grid'].split('-')[0],g['aim_um'],r['seed'],g['ramp_ms']):r
                   for g in prerequisite['conditions'] for r in g['cases']}
        records = {}
        for grid in GRIDS:
            for pair in references(grid):
                if pair['edge_mm'] != 6:
                    continue
                key = grid.PROTOCOL['id'].split('-')[0], pair['aim_um'], pair['seed'], pair['ramp_ms']
                old = archive[key]
                records[key] = dict(signature=old['signature_m_s'], wet=old['target_m_s'],
                                    target=self.meter.measure(pair)['times']['dry'], margin=old['margin_frames'])
        for study in ('RE14','RE15'):
            require({k[2] for k in records}.isdisjoint(PROTOCOL[study]['seeds']) and
                    {k[3] for k in records}.isdisjoint(PROTOCOL[study]['ramps_ms']), 'Reused attacks')
        require(all(set(PROTOCOL['RE14'][key]).isdisjoint(PROTOCOL['RE15'][key])
                    for key in ('seeds','ramps_ms')), 'Overlapping validation grids')
        records.update(fresh(self.meter, self.turbulence.meter))
        groups = []
        for aim in (0,100):
            curve = calibrate([self.meter.measure(p) for p in references(xa20)
                               if p['aim_um']==aim], 'dry', 6)
            rows = []
            clocks = {}
            for (grid,a,seed,ramp), record in records.items():
                if a != aim:
                    continue
                if ramp not in clocks:
                    clocks[ramp] = dict(output=interpolate([c['output'] for c in curve],ramp),
                                        previous=self.previous.predict(curve,ramp),
                                        affine=add(*self.affine.predict(curve,ramp)))
                seeds = PROTOCOL[grid]['seeds'] if grid in ('RE14','RE15') else next(
                    g.PROTOCOL['seeds'] for g in GRIDS if g.PROTOCOL['id'].split('-')[0]==grid)
                other = seeds[(seeds.index(seed)+1)%len(seeds)]
                shuffled = records[grid,a,other,ramp]['signature']
                require(other != seed and error(shuffled,record['wet']) > XA23['min_shuffled_error_m_s'],
                        'Unresolved shuffled seed')
                rows.append(dict(grid=grid,seed=seed,ramp_ms=ramp,margin_frames=record['margin'],
                                 target=record['target'],jet_m_s=record['signature'],shuffled_seed=other,
                                 shuffled_m_s=shuffled,**clocks[ramp]))
            for study in ('RE14','RE15'):
                training = [r for r in rows if r['grid'] in PROTOCOL[study]['training']]
                selected = [r for r in rows if r['grid']==study or r['grid'] in PROTOCOL[study].get('pooled',())]
                require({r['seed'] for r in training}.isdisjoint(r['seed'] for r in selected),
                        'Training leakage')
                offsets = {k:self.centered.offset(training,k) for k in ('affine','output')} if study=='RE14' else {}
                def freeze(r):
                    return dict(r,unchanged=add(r['affine'],offsets.get('affine',[0.]*3)),
                                matched=add(r['output'],offsets.get('output',[0.]*3)))
                groups.append(dict(study=study,aim_um=aim,offsets=offsets,
                                   training=list(map(freeze,training)),cases=list(map(freeze,selected))))
        return dict(protocol=PROTOCOL,groups=groups,reference_sha256=REFERENCE,
                    prefix_sha256=prerequisite['reference_sha256'],calibration_sha256=prerequisite['onset_sha256'],
                    source=prerequisite['source'], rights=prerequisite['rights'],
                    comparator=[type(s).__qualname__ for s in (self.previous,self.affine,self.centered)],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class JetForecastStudyConfig:
    def get_jet_forecast_measurement_class(self):
        return JetForecastMeasurement

    def get_jet_forecast_solver_class(self):
        from .luthier_jet_forecast_trial import JetForecastSolver
        return JetForecastSolver

    def get_jet_forecast_trial_class(self):
        from .luthier_jet_forecast_trial import JetForecastTrial
        return JetForecastTrial

    def configure_jet_forecast(self):
        from .luthier_jet_forecast_trial import JetForecastSolver, JetForecastTrial
        self.register(JetForecastMeasurement,self.get_jet_forecast_measurement_class(),singleton=True)
        self.register(JetForecastSolver,self.get_jet_forecast_solver_class(),singleton=True)
        self.register(JetForecastTrial,self.get_jet_forecast_trial_class(),singleton=True)
