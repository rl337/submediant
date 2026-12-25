"""XA22. Attribute 6 mm dry onset error before changing the clock."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_lag_study import read_pairs
from .luthier_lag_curve_study import PROTOCOL as RE07, interpolate
from .luthier_lag_curve_trial import LagCurveTrial

REFERENCE = 'f7a4ce6091c9213db652608c39a6a85634d6689480eb1b663e7dd5dc0ea6a48c'
CHANNELS = '836116274570bb626d3f277d8417be5d4135ffba526ce2caba97ca94bf0227ec'
PROTOCOL = dict(id='XA22-v1', seeds=[401,443,487,523,569,607],
                ramps_ms=[11,15,21,25,31,37,43,49,55], edge_mm=6, original=RE07,
                hypothesis='Affine pressure and lag trends reduce short dry timing error.',
                rule='At each aim beat output PCHIP by over two frames and RE07 at 10%. '
                     'Keep 2 ms limit and pooled secondary regression at most two frames.')


def attacks(protocol, reference, channels):
    name = protocol['id'].split('-')[0].lower()
    raw = Path(__file__).with_name('data').joinpath('luthier', name+'-pajupilli.json').read_bytes()
    require(sha256(raw).hexdigest() == reference, 'Changed attack observations')
    rows = json.loads(raw)
    pairs = read_pairs(json.dumps([r[:-1] for r in rows]).encode(), channels,
                       protocol['seeds'], protocol['ramps_ms'])
    for case, row in zip(pairs, rows, strict=True):
        require(case['pressure_delta_pa'] == 0 and case['residual_rms'] > 0, 'Unmatched attacks')
        case['peaks'] = dict(zip(('dry','hiss'), row[-1], strict=True))
        require(min(case['peaks'].values()) > 0, 'Invalid attack peak')
    return pairs


def difference(a, b):
    return [x-y for x,y in zip(a,b,strict=True)]


class DryOnsetMeasurement:
    def __init__(self, original: LagCurveTrial):
        self.original = original

    def baseline(self):
        prior = self.original.measurement.baseline()
        pairs = attacks(PROTOCOL, REFERENCE, CHANNELS)
        groups = []
        for group in prior['groups']:
            if group['channel'] != 'dry':
                continue
            aim = group['aim_um']
            curve = group['calibration']['6']
            cases = []
            for pair in pairs:
                if pair['edge_mm'] != 6 or pair['aim_um'] != aim:
                    continue
                row = self.original.measurement.lag.meter.measure(pair)
                ramp = pair['ramp_ms']
                target = row['times']['dry']
                previous = self.original.solver.predict(curve, ramp)
                output = interpolate([k['output'] for k in curve], ramp)
                pressure = row['times']['pressure']
                estimate = interpolate([k['pressure'] for k in curve], ramp)
                lag = difference(previous, estimate)
                cases.append(dict(seed=pair['seed'], ramp_ms=ramp, target=target,
                                  pressure=pressure, lag=row['dry_lag'], output=output,
                                  previous=previous, previous_error=difference(previous,target),
                                  pressure_error=difference(estimate,pressure),
                                  lag_error=difference(lag,row['dry_lag'])))
            groups.append(dict(aim_um=aim, calibration=curve, cases=cases))
        return dict(protocol=PROTOCOL, groups=groups, reference_sha256=REFERENCE,
                    source=prior['source'], rights=prior['rights'],
                    training_sha256=prior['training_sha256'], meter_sha256=prior['meter_sha256'],
                    comparator=type(self.original.solver).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class DryOnsetStudyConfig:
    def get_dry_onset_measurement_class(self):
        return DryOnsetMeasurement

    def get_dry_onset_solver_class(self):
        from .luthier_dry_onset_trial import DryOnsetSolver
        return DryOnsetSolver

    def get_dry_onset_trial_class(self):
        from .luthier_dry_onset_trial import DryOnsetTrial
        return DryOnsetTrial

    def configure_dry_onset(self):
        from .luthier_dry_onset_trial import DryOnsetSolver, DryOnsetTrial
        self.register(DryOnsetMeasurement, self.get_dry_onset_measurement_class(), singleton=True)
        self.register(DryOnsetSolver, self.get_dry_onset_solver_class(), singleton=True)
        self.register(DryOnsetTrial, self.get_dry_onset_trial_class(), singleton=True)
