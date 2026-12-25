"""RE04. Replay RE01 on seeded attacks after the excitation and offset checks."""
from dataclasses import asdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_excitation_trial import ExcitationTrial
from .luthier_jet_growth_study import JetGrowthMeasurement
from .luthier_jet_growth_trial import JetGrowthDesign
from .luthier_jet_study import ATTACKS, JetAttack
from .luthier_offset_trial import OffsetTrial

REFERENCE = '51ea3fe6883dbe9f76b08a260bf005202c9c9068489f3f7787cd84197a7646ed'
PROTOCOL = dict(
    id='RE04-v1', calibration_ms=[8, 60], validation_ms=[18, 32, 46],
    training_seed=17, validation_seeds=[17, 29], edges_mm=[6, 10], aim_um=[0, 100],
    hiss=[4, 0], rate_hz=48000, lung_pa=500, probe_x=.5, offset_tolerance=.0001,
    pressure='First three consecutive AC RMS bins above 1% and 10% of final 100 ms',
    output='First three consecutive RMS bins above 10% of final 100 ms. Peak bin 10 Hz.',
    hypothesis='Interpolate pressure growth on calibration ramps to improve RE01 onset '
               'without additional register misses. Preserve all non-tied edge orderings.',
    rule='Reduce median absolute error by more than one bin in every hiss and aim cell. '
         'Silence, missing crossings or invalid prerequisite evidence are inconclusive.',
    bin_ms=1, proxy_calibration=asdict(ATTACKS[0]))


def prerequisite(trial, key):
    raw = (json.dumps(trial.measurement.baseline(), indent=2, allow_nan=False)+'\n').encode()
    report = trial.compare(raw)
    require(report['verdicts'][key]=='verified', f'Inconclusive. Failed {key} prerequisite')
    return dict(id=key, baseline_sha256=sha256(raw).hexdigest(), trial_sha256=report['trial_sha256'])


class EnvelopeMeasurement:
    def __init__(self, excitation: ExcitationTrial, offset: OffsetTrial,
                 clock: JetGrowthMeasurement, proxy: JetGrowthDesign):
        self.excitation, self.offset = excitation, offset
        self.clock, self.proxy = clock, proxy

    def reference_bytes(self):
        return Path(__file__).with_name('data').joinpath('luthier', 're04-pajupilli.json').read_bytes()

    def baseline(self):
        raw = self.reference_bytes()
        require(sha256(raw).hexdigest()==REFERENCE, 'Inconclusive. RE04 reference mismatch')
        controls = [prerequisite(self.excitation, 'P68b'), prerequisite(self.offset, 'P69a')]
        origin = self.clock.baseline()
        calibration = ATTACKS[0]
        cases = []
        for hiss, aim, seed, ramp, mm, speed, onset, peak, early, late, plus, minus in json.loads(raw):
            require(0 <= early <= late and onset >= 0 and speed > 0 and peak > 0,
                    'Inconclusive. Missing attack')
            offset = self.offset.solver.estimate_tanh(PROTOCOL['probe_x'], plus, minus)
            nominal = -aim/(320+100*mm)
            require(abs(offset-nominal) <= PROTOCOL['offset_tolerance'],
                    'Inconclusive. Jet aim calibration')
            attack = JetAttack(ramp, mm, speed, onset, peak)
            predicted = self.proxy.growth_ms(attack, calibration, self.clock.travel(calibration))
            score = self.clock.measurement.score(attack, predicted+self.clock.travel(attack),
                                                 calibration.peak_hz)
            cases.append(dict(hiss=hiss, aim_um=aim, seed=seed, target=asdict(attack),
                              offset=offset, early_ms=early, growth_ms=late-early, before=score))
        groups = []
        for hiss, aim in product(PROTOCOL['hiss'], PROTOCOL['aim_um']):
            rows = [r for r in cases if r['hiss']==hiss and r['aim_um']==aim]
            train = [r for r in rows if r['target']['ramp_ms'] in PROTOCOL['calibration_ms']]
            held = [r for r in rows if r['target']['ramp_ms'] in PROTOCOL['validation_ms']]
            require(len(train)==4 and len(held)==12, 'Incomplete RE04 group')
            groups.append(dict(hiss=hiss, aim_um=aim, calibration=train, validation=held,
                               median_ms=median(r['before']['error_ms'] for r in held),
                               misses=sum(r['before']['register_miss'] for r in held)))
        return dict(protocol=PROTOCOL, source=origin['source'], rights=origin['rights'],
                    reference_sha256=REFERENCE, controls=controls, groups=groups,
                    comparator=type(self.proxy).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class EnvelopeStudyConfig:
    def get_envelope_measurement_class(self): return EnvelopeMeasurement

    def get_envelope_clock_class(self):
        from .luthier_envelope_trial import PressureClock
        return PressureClock

    def get_envelope_trial_class(self):
        from .luthier_envelope_trial import EnvelopeTrial
        return EnvelopeTrial

    def configure_envelope(self):
        from .luthier_envelope_trial import EnvelopeTrial, PressureClock
        self.register(EnvelopeMeasurement, self.get_envelope_measurement_class(), singleton=True)
        self.register(PressureClock, self.get_envelope_clock_class(), singleton=True)
        self.register(EnvelopeTrial, self.get_envelope_trial_class(), singleton=True)
