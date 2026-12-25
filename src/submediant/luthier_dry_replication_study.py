"""RE13. Freeze disjoint and pooled dry-output comparisons before replication."""
from hashlib import sha256
from pathlib import Path

from . import luthier_dry_onset_study as xa22
from . import luthier_seed_clock_study as re12
from .component_model import require
from .luthier_dry_onset_trial import DryOnsetTrial
from .luthier_lag_curve_study import interpolate

REFERENCE = '1bc5684922373917f56b0e37fe664cb5bafa61007ccdf2fcad570c87df61f034'
CHANNELS = '7202647bac6b2f5e1dcac2dd0e8015eb633cf490fa2ab7239822eeede2973978'
PROTOCOL = dict(id='RE13-v1', seeds=list(range(1001,1025)), ramps_ms=[14,19,28,35,41,50,54],
                original=xa22.PROTOCOL, hypothesis='The XA22 affine fit generalizes across seeds.',
                rule='All XA22 gates on fresh and pooled samples, separately at each aim.')


class DryReplicationMeasurement:
    def __init__(self, dry: DryOnsetTrial):
        self.dry = dry

    def baseline(self):
        original = self.dry.measurement.original
        calibration = original.measurement.baseline()
        datasets = {'XA22':xa22.attacks(xa22.PROTOCOL,xa22.REFERENCE,xa22.CHANNELS),
                    'RE12':xa22.attacks(re12.PROTOCOL,re12.REFERENCE,re12.CHANNELS),
                    'RE13':xa22.attacks(PROTOCOL,REFERENCE,CHANNELS)}
        for field in ('seed','ramp_ms'):
            prior = {c[field] for key in ('XA22','RE12') for c in datasets[key]}
            require(prior.isdisjoint(c[field] for c in datasets['RE13']), 'Reused dry attacks')
        groups = []
        for group in calibration['groups']:
            if group['channel'] != 'dry':
                continue
            curve, aim = group['calibration']['6'], group['aim_um']
            cases = []
            for grid, rows in datasets.items():
                for pair in rows:
                    if pair['edge_mm'] != 6 or pair['aim_um'] != aim:
                        continue
                    ramp = pair['ramp_ms']
                    target = original.measurement.lag.meter.measure(pair)
                    cases.append(dict(grid=grid,seed=pair['seed'],ramp_ms=ramp,
                                      target=target['times']['dry'],pressure=target['times']['pressure'],
                                      lag=target['dry_lag'],previous=original.solver.predict(curve,ramp),
                                      output=interpolate([k['output'] for k in curve],ramp)))
            groups.append(dict(aim_um=aim,calibration=curve,cases=cases))
        return dict(protocol=PROTOCOL,groups=groups,source=calibration['source'],
                    rights=calibration['rights'],reference_sha256=REFERENCE,
                    previous_sha256=[xa22.REFERENCE,re12.REFERENCE],
                    training_sha256=calibration['training_sha256'],
                    comparator=type(original.solver).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class DryReplicationStudyConfig:
    def get_dry_replication_measurement_class(self):
        return DryReplicationMeasurement

    def get_dry_replication_trial_class(self):
        from .luthier_dry_replication_trial import DryReplicationTrial
        return DryReplicationTrial

    def configure_dry_replication(self):
        from .luthier_dry_replication_trial import DryReplicationTrial
        self.register(DryReplicationMeasurement,self.get_dry_replication_measurement_class(),singleton=True)
        self.register(DryReplicationTrial,self.get_dry_replication_trial_class(),singleton=True)
