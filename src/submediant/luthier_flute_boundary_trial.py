"""XA24, XA02, XA03. Retain jet phase and isolate three acoustic boundaries."""
from hashlib import sha256
import json
from math import cos, log2, sin
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_flute_boundary_study import (
    FluteBoundaryMeasurement, K, OMEGA, PROTOCOL, TUBE, TiltMeter, error)
from .luthier_holes_study import FingeredBore
from .luthier_holes_trial import HolesSolver


class JetQuadrature:
    """Least-squares cosine and sine coefficients of the 6 ms velocity prefix."""
    def project(self, velocity):
        require(np.shape(velocity)==(288,) and np.isfinite(velocity).all(), 'Invalid jet prefix')
        phase = np.arange(48)*OMEGA
        sums = np.reshape(velocity,(6,48)) @ np.column_stack([np.cos(phase),np.sin(phase)])
        return self.resolve(sums)

    def resolve(self, sums):
        require(np.shape(sums)==(6,2) and np.isfinite(sums).all(), 'Invalid prefix moments')
        starts = 48*OMEGA*np.arange(6)
        x,y = np.transpose(sums)
        projection = np.sum((x+1j*y)*np.exp(1j*starts))
        # The 288-frame window spans 7.86 cycles. The two vectors are not orthogonal.
        phase = np.arange(288)*OMEGA
        basis = np.column_stack([np.cos(phase),np.sin(phase)])
        return np.linalg.solve(basis.T@basis,[projection.real,projection.imag]).tolist()


def prefix_cases(meter, rows):
    limits = PROTOCOL['XA24']
    projection = {(r['aim_um'],r['seed'],r['ramp_ms']):meter.resolve(r['local_sums']) for r in rows}
    for r in rows:
        aim, seed, ramp = r['aim_um'],r['seed'],r['ramp_ms']
        actual = projection[aim,seed,ramp]
        swapped = projection[aim,29 if seed==17 else 17,ramp]
        matched = error(actual,r['target_m_s'])
        shuffled = error(swapped,r['target_m_s'])
        yield dict(aim_um=aim,seed=seed,ramp_ms=ramp,coefficients_m_s=actual,error_m_s=matched,
                   reduction_m_s=r['error_m_s']-matched,shuffled_error_m_s=shuffled,
                   passed=matched<=limits['tolerance'] and matched<r['error_m_s'] and
                   shuffled>limits['shuffled_floor'])


class FluteBoundarySolver:
    def __init__(self, bore: HolesSolver, tilt: TiltMeter):
        self.bore, self.tilt = bore, tilt

    def cork(self, row):
        case = FingeredBore(TUBE,(0.,),(False,),TUBE.radius_m,row['depth_mm']*.001)
        p,u = self.bore.inlet(case,np.array([row['hz']]),TUBE.impedance)
        # A matched outgoing bore contributes exactly one normalized admittance.
        branch = complex((u/p*TUBE.impedance-1)[0])
        relative = abs(branch/complex(*row['target'])-1)
        return dict(depth_mm=row['depth_mm'],hz=row['hz'],admittance=[branch.real,branch.imag],
                    error=relative,reduction=row['error']-relative,
                    passed=relative<=1e-10 and relative<row['error'])

    def foot(self, row):
        reflection = np.array(row['real'])+1j*np.array(row['imag'])
        slope = np.polyfit(K,np.unwrap(np.angle(-reflection)),1)[0]
        radii = float((-.5*slope-TUBE.length_m)/TUBE.radius_m)
        delta = radii-row['target_radii']
        duplicate = radii>PROTOCOL['XA02']['duplicate_threshold']
        return dict(copies=row['copies'],radii=radii,delta=delta,duplicate=duplicate,
                    passed=abs(delta)<=1e-9 and duplicate==(row['copies']==2))

    def tilt_cases(self, rows):
        results = {(r['area_mm2'],r['bias'],r['drive_hz']):self.tilt.response(
            r['area_mm2'],r['bias'],r['drive_hz']) for r in rows}
        for r in rows:
            area,bias,drive = r['area_mm2'],r['bias'],r['drive_hz']
            actual = results[area,bias,drive]
            hz, ratios = actual['hz'],actual['ratios']
            tuning = abs(hz-r['target']['hz'])
            ratio = error(ratios,r['target']['ratios'])
            shift = 1200*log2(hz/results[90,bias,drive]['hz'])
            symmetry = error(ratios,[-x for x in results[area,-bias,drive]['ratios']])
            independent = abs(hz-results[area,0.,drive]['hz'])<=1e-7
            even = abs(ratios[0])>1e-4 if bias else max(map(abs,ratios))<1e-10
            change = area==90 or (shift < -5 and tuning<r['hz_error'] and
                                  (bias==0 or ratio<r['ratio_error']))
            yield dict(area_mm2=area,bias=bias,drive_hz=drive,**actual,shift_cents=shift,
                       hz_error=tuning,ratio_error=ratio,symmetry_error=symmetry,
                       tuning_gain_hz=r['hz_error']-tuning,ratio_gain=r['ratio_error']-ratio,
                       passed=independent and even and change and tuning<=1e-7 and
                       ratio<=1e-10 and symmetry<=1e-10)


class FluteBoundaryTrial:
    def __init__(self, measurement: FluteBoundaryMeasurement, meter: JetQuadrature,
                 solver: FluteBoundarySolver):
        self.measurement, self.meter, self.solver = measurement, meter, solver

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'Flute boundary baseline mismatch')
        phases = []
        for phase in PROTOCOL['XA24']['phases_rad']:
            output = self.meter.project(np.cos(OMEGA*np.arange(288)+phase))
            residual = error(output,[cos(phase),-sin(phase)])
            phases.append(dict(phase=phase,error_m_s=residual,passed=residual<=PROTOCOL['XA24']['tolerance']))
        prefix = list(prefix_cases(self.meter,before['prefix']))
        cork = [self.solver.cork(r) for r in before['cork']]
        foot = [self.solver.foot(r) for r in before['foot']]
        tilt = list(self.solver.tilt_cases(before['tilt']))
        def verdict(rows):
            return 'verified' if rows and all(r['passed'] for r in rows) else 'refuted'
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    solver=type(self.solver).__qualname__,meter=type(self.meter).__qualname__,
                    phases=phases,prefix=prefix,cork=cork,foot=foot,tilt=tilt,
                    verdicts=dict(XA24=verdict(phases+prefix),XA02=verdict(cork+foot),XA03=verdict(tilt)))
