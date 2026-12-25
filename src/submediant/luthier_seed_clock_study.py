"""RE12. Freeze timing residuals by seed on disjoint ramp grids."""
from hashlib import sha256
from pathlib import Path

from . import luthier_lag_curve_study as re07
from . import luthier_hiss_study as re09
from . import luthier_dry_onset_study as xa22
from .component_model import require
from .luthier_dry_onset_trial import DryOnsetTrial, add

REFERENCE = 'f9c1f78293f81ec15eb3f4eada57183b2c8c2589ebc1e42e5c8b8f79618d126c'
CHANNELS = '034f9e8c8698e4c756128b6531dea24f5546975228932ac3b0a3daca0c38cd53'
PROTOCOL = dict(id='RE12-v1', seeds=[641,683,727,773,811,853,907,953],
                ramps_ms=[9,13,17,23,27,33,39,45,51,57], original=xa22.PROTOCOL,
                hypothesis='A seed-balanced offset reduces dry onset error at both aims.',
                rule='Keep XA22 gates and also beat equally centered output by over two '
                     'frames without secondary regression above two frames at either aim.')


class SeedClockMeasurement:
    def __init__(self, dry: DryOnsetTrial):
        self.dry = dry

    def baseline(self):
        prior = self.dry.measurement.original
        calibration = prior.measurement.baseline()
        meter = prior.measurement.lag.meter
        sources = (re07, re09, xa22)
        training = [pair for s in sources for pair in xa22.attacks(s.PROTOCOL,s.REFERENCE,s.CHANNELS)]
        validation = xa22.attacks(PROTOCOL,REFERENCE,CHANNELS)
        require({r['seed'] for r in training}.isdisjoint(PROTOCOL['seeds']) and
                {r['ramp_ms'] for r in training}.isdisjoint(PROTOCOL['ramps_ms']), 'Reused attacks')
        groups = []
        for group in calibration['groups']:
            if group['channel'] != 'dry':
                continue
            aim, curve = group['aim_um'], group['calibration']['6']
            def measured(rows):
                cases = []
                for pair in rows:
                    if pair['aim_um'] != aim or pair['edge_mm'] != 6:
                        continue
                    ramp = pair['ramp_ms']
                    target = meter.measure(pair)['times']['dry']
                    output = re07.interpolate([p['output'] for p in curve],ramp)
                    affine = add(*self.dry.solver.predict(curve,ramp))
                    cases.append(dict(seed=pair['seed'], ramp_ms=ramp, target=target,
                                      output=output, affine=affine, previous=prior.solver.predict(curve,ramp)))
                return cases
            groups.append(dict(aim_um=aim, training=measured(training), cases=measured(validation)))
        return dict(protocol=PROTOCOL, groups=groups, source=calibration['source'],
                    rights=calibration['rights'], reference_sha256=REFERENCE,
                    development_sha256=[s.REFERENCE for s in sources],
                    training_sha256=calibration['training_sha256'],
                    comparator=type(self.dry.solver).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class SeedClockStudyConfig:
    def get_seed_clock_measurement_class(self):
        return SeedClockMeasurement

    def get_seed_clock_solver_class(self):
        from .luthier_seed_clock_trial import SeedClockSolver
        return SeedClockSolver

    def get_seed_clock_trial_class(self):
        from .luthier_seed_clock_trial import SeedClockTrial
        return SeedClockTrial

    def configure_seed_clock(self):
        from .luthier_seed_clock_trial import SeedClockSolver, SeedClockTrial
        self.register(SeedClockMeasurement, self.get_seed_clock_measurement_class(), singleton=True)
        self.register(SeedClockSolver, self.get_seed_clock_solver_class(), singleton=True)
        self.register(SeedClockTrial, self.get_seed_clock_trial_class(), singleton=True)
