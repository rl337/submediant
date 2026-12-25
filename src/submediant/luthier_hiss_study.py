"""RE09. Preserve RE07 on the new grid before adding direct residual timing."""
from hashlib import sha256
import json
from math import log2
from pathlib import Path

from .component_model import require
from .luthier_lag_study import read_pairs
from .luthier_lag_curve_study import PROTOCOL as RE07, interpolate
from .luthier_lag_curve_trial import LagCurveTrial
from .luthier_residual_trial import ResidualTrial

REFERENCE = '86210e50f6cdc2431876ce93f5967e58170a4f74a4f108a49b94ce793b07cd4f'
CHANNELS = '95f30d2b8e3a464126198824161a77fd6e9b24b7e6a57628a02ddfb805adfdb3'
PROTOCOL = dict(id='RE09-v1', seeds=[251,307,379], ramps_ms=[12,20,26,30,36,44,52,58],
                original=RE07, hypothesis='Separate direct and cross timing shifts improve '
                'short-edge wet onset over RE07 while preserving every matched output gate.',
                rule='Lower 10% median absolute error than RE07 for 6 mm with hiss at both aims. '
                     'Keep dry and long-edge forecasts unchanged. Require every RE07 gate.')


class HissMeasurement:
    def __init__(self, residual: ResidualTrial, original: LagCurveTrial):
        self.residual, self.original = residual, original

    def baseline(self):
        evidence = (json.dumps(self.residual.measurement.baseline(),indent=2,allow_nan=False)+'\n').encode()
        diagnostic = self.residual.compare(evidence)
        require(diagnostic['verdict']=='verified', 'Inconclusive. XA21 failed')
        prior = self.original.measurement.baseline()
        require(prior['training_sha256']==diagnostic['training_sha256'], 'Training mismatch')
        raw = Path(__file__).with_name('data').joinpath('luthier','re09-pajupilli.json').read_bytes()
        require(sha256(raw).hexdigest()==REFERENCE, 'Changed RE09 fixture')
        rows = json.loads(raw)
        pairs = read_pairs(json.dumps([r[:-1] for r in rows]).encode(), CHANNELS,
                           PROTOCOL['seeds'], PROTOCOL['ramps_ms'])
        meter = self.original.measurement.lag.meter
        groups = []
        for group in prior['groups']:
            aim, channel = group['aim_um'], group['channel']
            cases = []
            for pair, row in zip(pairs, rows, strict=True):
                if pair['aim_um']!=aim:
                    continue
                require(pair['pressure_delta_pa']==0 and pair['residual_rms']>0, 'Unpaired attack')
                mm, ramp = pair['edge_mm'], pair['ramp_ms']
                calibration = group['calibration'][str(mm)]
                matched = interpolate([p['output'] for p in calibration], ramp)
                previous = self.original.solver.predict(calibration,ramp)
                peak = row[-1][int(channel=='hiss')]
                require(peak>0, 'Missing register')
                cases.append(dict(seed=pair['seed'], ramp_ms=ramp, edge_mm=mm,
                                  target=meter.measure(pair)['times'][channel], peak_hz=peak,
                                  register_miss=abs(log2(peak/RE07['predicted_hz']))>.5,
                                  output=matched, previous=previous))
            groups.append(dict(aim_um=aim,channel=channel,cases=cases))
        shifts = [{k:c[k] for k in ('aim_um','seed','ramp_ms','direct_frames','cross_frames')}
                  for c in diagnostic['cases']]
        return dict(protocol=PROTOCOL, groups=groups, shifts=shifts, source=prior['source'],
                    rights=prior['rights'], reference_sha256=REFERENCE,
                    training_sha256=prior['training_sha256'], residual_sha256=diagnostic['reference_sha256'],
                    prerequisite_sha256=diagnostic['baseline_sha256'],
                    comparator=type(self.original.solver).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class HissStudyConfig:
    def get_hiss_measurement_class(self): return HissMeasurement
    def get_hiss_solver_class(self):
        from .luthier_hiss_trial import HissSolver
        return HissSolver

    def get_hiss_trial_class(self):
        from .luthier_hiss_trial import HissTrial
        return HissTrial

    def configure_hiss(self):
        from .luthier_hiss_trial import HissSolver, HissTrial
        self.register(HissMeasurement, self.get_hiss_measurement_class(), singleton=True)
        self.register(HissSolver, self.get_hiss_solver_class(), singleton=True)
        self.register(HissTrial, self.get_hiss_trial_class(), singleton=True)
