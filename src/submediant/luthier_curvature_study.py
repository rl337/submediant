"""RE05. Freeze two-point RE04 and calibration-matched output interpolation."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from scipy.interpolate import PchipInterpolator

from .component_model import require
from .luthier_envelope_study import EnvelopeMeasurement
from .luthier_envelope_trial import PressureClock, PressureRise
from .luthier_jet_study import JetAttack, JetMeasurement

REFERENCE = '731c945b6f0a865bb641ef2cd1e455c0eef872606c6018bf3616652d7701bf42'
PROTOCOL = dict(
    id='RE05-v1', training_seed=17, training_ms=[8,18,32,46,60],
    seeds=[43,71,101], ramps_ms=[14,22,28,38,42,54], edges_mm=[6,10],
    limits_ms=[2.,1.], lead_limit_ms=2., peak_hz=1310,
    hypothesis='Interpolated pressure growth with median output lag improves on '
               'RE04 and matched output PCHIP per edge and predicts signed lead.',
    rule='Require lower median absolute errors than both controls per edge within limits. '
         'Improve median absolute lead error over RE04 within limit. No additional '
         'sign mistakes versus output interpolation or half-octave misses in any group.')


@dataclass(frozen=True)
class Calibration:
    pressure: PressureRise
    output_ms: int


def training(group, mm):
    rows = [r for r in group['calibration']+group['validation']
            if r['target']['distance_mm']==mm and r['seed']==PROTOCOL['training_seed']]
    points = sorted(rows, key=lambda r: r['target']['ramp_ms'])
    require([r['target']['ramp_ms'] for r in points]==PROTOCOL['training_ms'], 'Bad calibration')
    return tuple(Calibration(PressureRise(r['target']['ramp_ms'], r['early_ms'], r['growth_ms']),
                             r['target']['onset_ms']) for r in points)


class CurvatureMeasurement:
    def __init__(self, envelope: EnvelopeMeasurement, clock: PressureClock, meter: JetMeasurement):
        self.envelope, self.clock, self.meter = envelope, clock, meter

    def reference_bytes(self):
        return Path(__file__).with_name('data').joinpath('luthier', 're05-pajupilli.json').read_bytes()

    def baseline(self):
        raw = self.reference_bytes()
        require(sha256(raw).hexdigest()==REFERENCE, 'Inconclusive. RE05 reference mismatch')
        previous = self.envelope.baseline()
        groups = []
        for group in previous['groups']:
            hiss, aim = group['hiss'], group['aim_um']
            held = [r for r in json.loads(raw) if r[:2]==[hiss,aim]]
            expected = product(PROTOCOL['seeds'], PROTOCOL['ramps_ms'], PROTOCOL['edges_mm'])
            require([tuple(r[2:5]) for r in held]==list(expected), 'Incomplete validation grid')
            curves = {mm: training(group,mm) for mm in PROTOCOL['edges_mm']}
            outputs = {mm: PchipInterpolator(PROTOCOL['training_ms'], [p.output_ms for p in points])
                       for mm, points in curves.items()}
            cases = []
            for _, _, seed, ramp, mm, speed, onset, peak, early, late, plus, minus in held:
                require(speed>0 and onset>=0 and peak>0 and 0<=early<=late, 'Missing attack')
                offset = self.envelope.offset.solver.estimate_tanh(.5, plus, minus)
                require(abs(offset+aim/(320+100*mm))<=.0001, 'Invalid jet offset')
                target = JetAttack(ramp,mm,speed,onset,peak)
                curve = curves[mm]
                old = self.clock.predict((curve[0].pressure,curve[-1].pressure), ramp)
                cases.append(dict(seed=seed, target=asdict(target),
                                  previous=self.meter.score(target,sum(old),PROTOCOL['peak_hz']),
                                  output=self.meter.score(target,float(outputs[mm](ramp)),PROTOCOL['peak_hz'])))
            groups.append(dict(hiss=hiss, aim_um=aim, cases=cases,
                               training={str(k):[asdict(p) for p in v] for k,v in curves.items()}))
        return dict(protocol=PROTOCOL, groups=groups, source=previous['source'], rights=previous['rights'],
                    controls=previous['controls'], training_sha256=previous['reference_sha256'],
                    reference_sha256=REFERENCE, comparator=type(self.clock).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class CurvatureStudyConfig:
    def get_curvature_measurement_class(self): return CurvatureMeasurement
    def get_curvature_clock_class(self):
        from .luthier_curvature_trial import GrowthCurve
        return GrowthCurve

    def get_curvature_trial_class(self):
        from .luthier_curvature_trial import CurvatureTrial
        return CurvatureTrial

    def configure_curvature(self):
        from .luthier_curvature_trial import CurvatureTrial, GrowthCurve
        self.register(CurvatureMeasurement, self.get_curvature_measurement_class(), singleton=True)
        self.register(GrowthCurve, self.get_curvature_clock_class(), singleton=True)
        self.register(CurvatureTrial, self.get_curvature_trial_class(), singleton=True)
