"""XA24, XA02, XA03. Fixed jet averages and synthetic acoustic controls."""
from dataclasses import asdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from .component_model import require
from .luthier_bell_load_study import HZ, K, TUBE
from .luthier_bell_load_trial import BellLoadSolver
from .luthier_bore_study import Cylinder
from .luthier_holes_study import FingeredBore
from .luthier_holes_trial import HolesSolver
from .luthier_offset_trial import JetSettings
from .luthier_turbulence_study import TurbulenceMeasurement, error
from .luthier_turbulence_trial import TurbulenceMeter

REFERENCE = 'ba51f88bef8acfc9560643cfb06d96ffd55f82c7736b1a213d9a903e2529c877'
PIPE = Cylinder(.54, .009)
OMEGA = 2*np.pi*1310/48000
PROTOCOL = dict(
    id='XA24-XA02-XA03-v1', speed_m_s=344., density_kg_m3=1.2,
    XA24=dict(rate_hz=48000, cutoff=288, window=48, projection_hz=1310, lung_pa=500, edge_mm=6,
              phases_rad=[0., np.pi/2, np.pi, -np.pi/3], tolerance=1e-10, shuffled_floor=1e-6,
              rule='Improve on signed means per pair. Recover known and direct quadratures in m/s. '
                   'Every swapped seed must exceed floor. Require positive margin to all brackets.'),
    XA02=dict(tube=asdict(TUBE), cork_mm=[5,10,17], probe_hz=[100,750,2000,3500],
              phase_hz=HZ.tolist(), correction_radii=.6133, duplicate_threshold=.92,
              rule='Improve each relative admittance error to <=1e-10. Recover release, single and '
                   'double correction within 1e-9 radii. Flag only double.'),
    XA03=dict(pipe=asdict(PIPE), mouth_length_m=.006, apertures_mm2=[90,55], bias=[0.,-.2,.2],
              drive_hz=[270,300], amplitude=.8, harmonics=[1,2,4],
              rule='Match first mode within 1e-7 Hz and signed flow ratios within 1e-10. '
                   'Narrowing lowers tuning >5 cents and improves tuning and biased ratio errors. '
                   'Bias preserves tuning, reverses even terms and induces |H2/H1|>1e-4.'))


def quadratures(observations, turbulence, meter):
    index = {(g['aim_um'], r['seed'], g['ramp_ms']):r for g in turbulence['conditions']
             if g['grid'].startswith('XA20-') for r in g['cases']}
    phase = OMEGA*np.arange(288)
    basis = np.column_stack([np.cos(phase), np.sin(phase)])
    rows = []
    for key, row in zip(sorted(index), observations, strict=True):
        aim, seed, ramp, bins, target = row
        source = index[key]
        margin = min(source['left_frames'].values())-288
        require((aim,seed,ramp)==key and margin>0 and len(target)==2 and
                np.shape(bins)==(6,4) and np.isfinite(bins).all() and np.isfinite(target).all()
                and [b[:2] for b in bins]==source['moments'], 'XA24 unmatched prefix')
        means = meter.signature(source['moments'])[::2]
        prior = np.linalg.lstsq(basis, np.repeat(means,48), rcond=None)[0].tolist()
        rows.append(dict(aim_um=aim, seed=seed, ramp_ms=ramp, margin_frames=margin,
                         local_sums=[b[2:] for b in bins], target_m_s=target, prior_m_s=prior,
                         error_m_s=error(prior,target)))
    require(len(rows)==20, 'XA24 incomplete observations')
    return rows


def cork_cases():
    for mm,hz in product(PROTOCOL['XA02']['cork_mm'], PROTOCOL['XA02']['probe_hz']):
        kl = 2*np.pi*hz/344*mm/1000
        reflection = np.exp(-2j*kl)
        target = (1-reflection)/(1+reflection)
        yield dict(depth_mm=mm, hz=hz, target=[float(target.real),float(target.imag)],
                   lumped_imag=float(kl), error=float(abs(1j*kl/target-1)))


def tilt_target(area, bias, drive):
    """Phase closure and logistic cosine integrals for unit source flow."""
    length = PIPE.length_m
    mass_length = .006*np.pi*PIPE.radius_m**2/(area*1e-6)
    wave_number = brentq(lambda k:k*length+np.arctan(k*mass_length)-np.pi,0,np.pi/length)
    theta = np.arange(2048)*2*np.pi/2048
    jet = 2/(1+np.exp(-2*(.8*np.cos(theta)+bias))) - 2/(1+np.exp(-2*bias))
    def flow(n):
        k = n*drive*2*np.pi/344
        return np.mean(jet*np.cos(n*theta))/(np.cos(k*length)+np.sin(k*length)/(k*mass_length))
    return dict(hz=float(wave_number*344/(2*np.pi)), ratios=[float(flow(n)/flow(1)) for n in (2,4)])


class TiltMeter:
    def __init__(self, bore: HolesSolver):
        self.bore = bore

    def response(self, area, bias, drive):
        tube = FingeredBore(PIPE,(),())
        def balance(hz):
            p,u = self.bore.inlet(tube,hz,0.)
            load = 2j*np.pi*hz*1.2*.006/(area*1e-6)
            return (p/load+u).real
        fundamental = brentq(balance,200.,344/(2*PIPE.length_m))
        jet = JetSettings('tanh',1.,bias,None)
        samples = [jet.transfer(.8*np.cos(t)) for t in 2*np.pi*np.arange(256)/256]
        orders = np.array([1,2,4])
        flow = np.fft.rfft(samples).real[orders]/balance(orders*drive)
        return dict(hz=fundamental,ratios=(flow[1:]/flow[0]).tolist())


class FluteBoundaryMeasurement:
    def __init__(self, turbulence: TurbulenceMeasurement, meter: TurbulenceMeter,
                 bell: BellLoadSolver, tilt: TiltMeter):
        self.turbulence, self.meter, self.bell, self.tilt = turbulence, meter, bell, tilt

    def baseline(self):
        raw = Path(__file__).with_name('data').joinpath('luthier','xa24-pajupilli.json').read_bytes()
        require(sha256(raw).hexdigest()==REFERENCE, 'XA24 fixture mismatch')
        previous = self.turbulence.baseline()
        prefix = quadratures(json.loads(raw),previous,self.meter)
        foot = []
        for kind,copies in [('release',0),('unflanged',1),('unflanged',2)]:
            z,_ = self.bell.observe(kind,1.,False)
            reflection = (z-1)/(z+1)*np.exp(-2j*K*TUBE.radius_m*.6133*(copies==2))
            foot.append(dict(load=kind,copies=copies,target_radii=copies*.6133,
                             real=reflection.real.tolist(),imag=reflection.imag.tolist()))
        p = PROTOCOL['XA03']
        tilt = []
        for a,b,f in product(p['apertures_mm2'],p['bias'],p['drive_hz']):
            target,prior = tilt_target(a,b,f), self.tilt.response(90,b,f)
            tilt.append(dict(area_mm2=a,bias=b,drive_hz=f,target=target,prior=prior,
                             hz_error=abs(target['hz']-prior['hz']),
                             ratio_error=error(target['ratios'],prior['ratios'])))
        return dict(protocol=PROTOCOL,measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    source=previous['source'],rights=previous['rights'],fixture_sha256=REFERENCE,
                    xa23_sha256=previous['reference_sha256'],xa20_sha256=previous['onset_sha256']['XA20-v1'],
                    implementations=[type(obj).__qualname__ for obj in
                                     (self.turbulence,self.meter,self.bell,self.tilt,self.tilt.bore)],
                    prefix=prefix,cork=list(cork_cases()),foot=foot,tilt=tilt)
