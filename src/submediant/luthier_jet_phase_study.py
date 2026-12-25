"""RE18 and RE19. Freeze historical baselines on fresh attacks before changing the predictor."""
from hashlib import sha256
from itertools import product
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import fmean

from .component_model import require
from .luthier_dry_onset_trial import add
from .luthier_flute_boundary_trial import JetQuadrature
from .luthier_jet_forecast_study import JetForecastMeasurement, PROTOCOL as ORIGINAL
from .luthier_jet_forecast_trial import JetForecastSolver
from .luthier_lag_curve_study import calibrate, interpolate
from .luthier_turbulence_study import error, references, xa20

REFERENCE = 'd30e1bfadd0c0fe2b4f875553531cc83975daae3b7466962ca205a08a0e441c9'
PROTOCOL = dict(
    id='RE18-RE19-v1', original=ORIGINAL, frequency_hz=1310, cutoff_frames=288,
    RE18=dict(prior='RE14',seeds=list(range(1301,1365)),ramps_ms=[18.25,26.25,34.25,42.25,50.25],
              hypothesis='Log modal amplitude improves the seed-balanced dry forecast.'),
    RE19=dict(prior='RE15',seeds=list(range(1401,1465)),ramps_ms=[16.75,24.75,32.75,40.75,48.75,56.75],
              pooled=['XA22','RE12','RE13','RE14','RE15'],
              hypothesis='Normalized quadratures improve the affine dry forecast.'),
    rule='Keep all original gates and also beat the original jet predictor at 10% per aim and pool.')


def dry_target(meter, scans):
    margin = []
    values = []
    require(len(scans)==3, 'Missing pressure, dry or wet scan')
    for scan in scans:
        require(len(scan)==3, 'Missing threshold')
        times = []
        for coarse,first,last,left,right in scan:
            require(first<=coarse<=last and coarse%48==0 and left<=0<right
                    and isfinite(left) and isfinite(right), 'Invalid crossing')
            margin.append(first-1-PROTOCOL['cutoff_frames'])
            times.append(meter.crossing(first,left,right))
        values.append(times)
    require(min(margin)>0, 'Jet prefix includes onset')
    return values[1],min(margin)


def fresh_grid(archive):
    seeds = {k[1] for k in archive}
    ramps = {k[2] for k in archive}
    fresh = {}
    for grid in ('RE18','RE19'):
        p = PROTOCOL[grid]
        require(seeds.isdisjoint(p['seeds']) and ramps.isdisjoint(p['ramps_ms']), 'Attack reuse')
        fresh.update(dict.fromkeys(product((0,100),p['seeds'],p['ramps_ms']),grid))
        seeds.update(p['seeds'])
        ramps.update(p['ramps_ms'])
    return fresh


class JetPhaseMeasurement:
    def __init__(self, prior: JetForecastMeasurement, forecast: JetForecastSolver, meter: JetQuadrature):
        self.prior, self.forecast, self.meter = prior, forecast, meter

    def observe(self, raw, archive):
        fresh = fresh_grid(archive)
        records = {}
        for aim,seed,ramp,bins,target,*scans in json.loads(raw):
            key = aim,seed,ramp
            require(key not in records and (key in fresh or key in archive), 'Unpaired jet attack')
            signature = self.prior.turbulence.meter.signature([b[:2] for b in bins])
            pair = self.meter.resolve([b[2:] for b in bins])
            residual = error(pair,target)
            require(residual<=1e-10,'Quadrature mismatch')
            if key in fresh:
                grid = fresh[key]
                seeds = PROTOCOL[grid]['seeds']
                other = seeds[(seeds.index(seed)+1)%len(seeds)]
                times,margin = dry_target(self.prior.meter,scans)
                row = dict(seed=seed,ramp_ms=ramp,grid=grid,shuffled_seed=other,
                           target=times,margin_frames=margin,jet_m_s=signature)
            else:
                row = archive[key]
                require(not scans and signature==row['jet_m_s'] and row['margin_frames']>0,
                        'Historical jet mismatch')
            rms = sqrt(fmean(v*v for v in signature[1::2]))
            require(rms>0, 'Unresolved jet energy')
            records[key] = dict(row,mode_m_s=[*pair,rms],paired_error_m_s=residual,wet=target)
        require(len(records)==len(archive)+len(fresh),'Incomplete attacks')
        for (aim,seed,ramp),r in records.items():
            other = records[aim,r['shuffled_seed'],ramp]
            swap = error(other['mode_m_s'][:2],r['wet'])
            require(other['grid']==r['grid'] and swap>1e-6,'Unresolved swapped excitation')
            r.update(shuffled_mode_m_s=other['mode_m_s'],swap_error_m_s=swap)
        return records

    def group(self, prior, records, curve):
        aim = prior['aim_um']
        original = prior['study']
        study = 'RE18' if original=='RE14' else 'RE19'
        model = self.forecast.fit(original,prior['training'])
        offsets = prior['offsets']
        fit, cases, clocks = [],[],{}
        for (a,seed,ramp),r in records.items():
            grid = r['grid']
            train = grid in ORIGINAL[original]['training']
            if a!=aim or not (train or grid==study or grid in PROTOCOL[study].get('pooled',())):
                continue
            if ramp not in clocks:
                clocks[ramp] = dict(output=interpolate([c['output'] for c in curve],ramp),
                                    previous=self.prior.previous.predict(curve,ramp),
                                    affine=add(*self.prior.affine.predict(curve,ramp)))
            clock = clocks[ramp]
            unchanged = add(clock['affine'],offsets.get('affine',[0.]*3))
            frozen = dict(grid=grid,seed=seed,ramp_ms=ramp,target=r['target'],unchanged=unchanged,
                          mode_m_s=r['mode_m_s'],margin_frames=r['margin_frames'],
                          paired_error_m_s=r['paired_error_m_s'],swap_error_m_s=r['swap_error_m_s'])
            if train:
                fit.append(frozen)
            else:
                incumbent = add(unchanged,self.forecast.predict(model,ramp,r['jet_m_s']))
                cases.append(dict(frozen,**clock,incumbent=incumbent,shuffled_seed=r['shuffled_seed'],
                                  shuffled_mode_m_s=r['shuffled_mode_m_s'],
                                  matched=add(clock['output'],offsets.get('output',[0.]*3))))
        require(len(fit)==len(prior['training']) and
                {r['seed'] for r in fit}.isdisjoint(r['seed'] for r in cases),'Training leakage')
        return dict(study=study,aim_um=aim,original_fit=model,training=fit,cases=cases)

    def baseline(self):
        raw = Path(__file__).with_name('data').joinpath('luthier','re18-re19-pajupilli.json').read_bytes()
        require(sha256(raw).hexdigest()==REFERENCE,'Jet phase fixture mismatch')
        old = self.prior.baseline()
        archive = {(g['aim_um'],r['seed'],r['ramp_ms']):r for g in old['groups']
                   for r in g['training']+g['cases']}
        records = self.observe(raw,archive)
        curves = {aim:calibrate([self.prior.meter.measure(p) for p in references(xa20)
                                 if p['aim_um']==aim],'dry',6) for aim in (0,100)}
        groups = [self.group(g,records,curves[g['aim_um']]) for g in old['groups']]
        return dict(protocol=PROTOCOL,reference_sha256=REFERENCE,source=old['source'],rights=old['rights'],
                    prior_sha256=sha256(json.dumps(old).encode()).hexdigest(),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    controls=[type(s).__qualname__ for s in (self.prior,self.forecast,self.meter)],
                    groups=groups)
