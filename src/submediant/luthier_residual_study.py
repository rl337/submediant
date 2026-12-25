"""XA21. Separate dry, direct and cross energy on the XA20 short edge."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_lag_trial import LagTrial

REFERENCE = '4380f8b2102cb2d03cb4abca195e97d495a6ad14d59d299a7b52894daa440301'
PROTOCOL = dict(id='XA21-v1', edge_mm=6, window_frames=48, shifts=[0,24],
                normalized_energy_limit=1e-10, threshold=.01, minimum_shift_frames=2,
                hypothesis='Signed cross energy recovers wet power and threshold labels. '
                'Ignoring it changes at least one 10% persistent crossing by over two frames.',
                rule='Both signs and lower total absolute error on each grid. Require all '
                'energies and classifications within limits, no interpolation across seeds.')


class ResidualMeasurement:
    def __init__(self, lag: LagTrial):
        self.lag = lag

    def baseline(self):
        evidence = (json.dumps(self.lag.measurement.baseline(),indent=2,allow_nan=False)+'\n').encode()
        training = self.lag.compare(evidence)
        require(training['verdict']=='verified', 'Inconclusive. XA20 failed')
        raw = Path(__file__).with_name('data').joinpath('luthier','xa21-pajupilli.json').read_bytes()
        require(sha256(raw).hexdigest()==REFERENCE, 'XA21 reference mismatch')
        controls = [c for c in training['cases'] if c['edge_mm']==PROTOCOL['edge_mm']]
        cases = []
        for record, prior in zip(json.loads(raw),controls,strict=True):
            aim, seed, ramp, origin, independent, *grids = record
            require((aim,seed,ramp,origin)==(prior['aim_um'],prior['seed'],prior['ramp_ms'],
                    prior['signals']['dry'][1]['first']), 'Unpaired XA21 observation')
            separate = []
            for _, first, _, left, right in independent:
                require(left<=0<right, 'Invalid power bracket')
                separate.append(self.lag.meter.crossing(first,left,right))
            windows = []
            for shift, grid in zip(PROTOCOL['shifts'],grids,strict=True):
                for offset, (dry,direct,cross,wet) in zip(range(-2,3),grid,strict=True):
                    summed = dry+direct
                    windows.append(dict(shift=shift, start=origin+offset*48+shift, dry=dry,
                                        direct=direct, cross=cross, target=wet, separate=summed,
                                        error=abs(summed-wet)))
            cases.append(dict(aim_um=aim,seed=seed,ramp_ms=ramp,windows=windows,
                              dry=prior['times']['dry'], wet=prior['times']['hiss'], separate=separate))
        return dict(protocol=PROTOCOL, cases=cases, reference_sha256=REFERENCE,
                    training_sha256=training['reference_sha256'], source=training['source'],
                    rights=training['rights'], meter_sha256=training['trial_sha256'],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ResidualStudyConfig:
    def get_residual_measurement_class(self): return ResidualMeasurement
    def get_residual_mixer_class(self):
        from .luthier_residual_trial import ResidualMixer
        return ResidualMixer

    def get_residual_trial_class(self):
        from .luthier_residual_trial import ResidualTrial
        return ResidualTrial

    def configure_residual(self):
        from .luthier_residual_trial import ResidualMixer, ResidualTrial
        self.register(ResidualMeasurement, self.get_residual_measurement_class(), singleton=True)
        self.register(ResidualMixer, self.get_residual_mixer_class(), singleton=True)
        self.register(ResidualTrial, self.get_residual_trial_class(), singleton=True)
