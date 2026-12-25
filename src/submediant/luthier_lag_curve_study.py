"""RE07. Freeze a matched output-only predictor after verifying XA20."""
from hashlib import sha256
from itertools import product
import json
from math import log2
from pathlib import Path
from statistics import median

from scipy.interpolate import PchipInterpolator

from .component_model import require
from .luthier_lag_study import PROTOCOL as XA20, read_pairs
from .luthier_lag_trial import LagTrial

REFERENCE = '756a514311d58a51ab69514b822479419fd98c8eb040cb6d4f1273f9cdf76e65'
CHANNELS = 'f342d6129cb8afa89fca40ae9e6ee410475ec6a5b6579a5d77c2ebae12d7a4fe'
PROTOCOL = dict(id='RE07-v1', seeds=[131,167,211], ramps_ms=[10,16,24,34,40,48,56],
                levels_percent=[5,10,20], primary_index=1, frames_per_ms=48, margin_frames=2,
                edge_limits_ms=[2,1], lead_limit_ms=2, predicted_hz=1310,
                hypothesis='Varying the pressure-to-output lag with ramp and level improves '
                'on direct interpolation of output at both edges.',
                rule='Improve each primary median by over two samples within limits. '
                'Limit lead error, retain signs and registers and guard secondary thresholds.')


def interpolate(values, ramp):
    return PchipInterpolator(XA20['ramps_ms'], values, axis=0, extrapolate=False)(ramp).tolist()


def calibrate(cases, channel, mm):
    rows = []
    for ramp in XA20['ramps_ms']:
        group = [c for c in cases if c['ramp_ms']==ramp and c['edge_mm']==mm]
        require([c['seed'] for c in group]==XA20['seeds'], 'Invalid calibration pairing')
        def center(vectors):
            return [median(col) for col in zip(*vectors, strict=True)]
        rows.append(dict(ramp_ms=ramp,
                         pressure=center([c['times']['pressure'] for c in group]),
                         lag=center([c[channel+'_lag'] for c in group]),
                         output=center([c['times'][channel] for c in group])))
    return rows


class LagCurveMeasurement:
    def __init__(self, lag: LagTrial):
        self.lag = lag

    def baseline(self):
        training = self.lag.measurement.baseline()
        evidence = (json.dumps(training,indent=2,allow_nan=False)+'\n').encode()
        control = self.lag.compare(evidence)
        require(control['verdict']=='verified','Inconclusive. XA20 failed')
        raw = Path(__file__).with_name('data').joinpath('luthier','re07-pajupilli.json').read_bytes()
        require(sha256(raw).hexdigest()==REFERENCE, 'Changed RE07 fixture')
        rows = json.loads(raw)
        # Separate the additional register columns from the XA20 observation layout.
        channels = json.dumps([r[:-1] for r in rows]).encode()
        pairs = read_pairs(channels,CHANNELS,PROTOCOL['seeds'],PROTOCOL['ramps_ms'])
        for case, row in zip(pairs,rows,strict=True):
            require(case['pressure_delta_pa']==0 and case['residual_rms']>0, 'Unmatched hiss')
            case['peaks'] = dict(zip(('dry','hiss'),row[-1],strict=True))
        groups = []
        for aim, channel in product((0,100),('dry','hiss')):
            calibration = [c for c in control['cases'] if c['aim_um']==aim]
            curves = {str(mm):calibrate(calibration,channel,mm) for mm in (6,10)}
            cases = []
            for case in pairs:
                if case['aim_um']!=aim:
                    continue
                mm, ramp = case['edge_mm'], case['ramp_ms']
                predicted = interpolate([p['output'] for p in curves[str(mm)]], ramp)
                peak = case['peaks'][channel]
                require(peak>0, 'Missing late peak')
                target = self.lag.meter.measure(case)['times'][channel]
                cases.append(dict(seed=case['seed'], ramp_ms=ramp, edge_mm=mm, target=target,
                                  output=predicted, peak_hz=peak,
                                  register_miss=abs(log2(peak/PROTOCOL['predicted_hz']))>.5))
            groups.append(dict(aim_um=aim, channel=channel, calibration=curves, cases=cases))
        return dict(protocol=PROTOCOL, groups=groups, source=control['source'], rights=control['rights'],
                    reference_sha256=REFERENCE, training_sha256=control['reference_sha256'],
                    prerequisite_sha256=control['baseline_sha256'], meter_sha256=control['trial_sha256'],
                    comparator='median-output-pchip-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class LagCurveStudyConfig:
    def get_lag_curve_measurement_class(self): return LagCurveMeasurement
    def get_lag_curve_solver_class(self):
        from .luthier_lag_curve_trial import LagCurveSolver
        return LagCurveSolver

    def get_lag_curve_trial_class(self):
        from .luthier_lag_curve_trial import LagCurveTrial
        return LagCurveTrial

    def configure_lag_curve(self):
        from .luthier_lag_curve_trial import LagCurveSolver, LagCurveTrial
        self.register(LagCurveMeasurement, self.get_lag_curve_measurement_class(), singleton=True)
        self.register(LagCurveSolver, self.get_lag_curve_solver_class(), singleton=True)
        self.register(LagCurveTrial, self.get_lag_curve_trial_class(), singleton=True)
