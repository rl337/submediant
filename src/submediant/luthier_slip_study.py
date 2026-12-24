"""STR04. Measure slip transitions and the first eight bridge harmonics."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from .bowed_continuity import ContinuousBowedOptions
from .bowed_performance import BowTechnique
from .bowed_physics import PhysicsHarmonicFactory, definition, scratch_model
from .component_model import require


PROTOCOL = dict(
    id='STR04-v1', frequency_hz=220, impedance_ns_m=.4,
    static_coefficient=.8, sliding_coefficient=.31,
    normal_n=[.033, .127, .413, 1.17], speed_m_s=[.11, .23],
    bridge_fraction=[.10, .15, .20], measured_cycles=[10, 30], lift_cycle=31,
    samples_per_period=80, reference_steps=[160, 320],
    classification='Stick to slip transitions per period. No sustained onset if fewer '
                   'than 11 releases in 21 periods. One if at least 18 cycles have '
                   'one each and total is 19–23. Multiple above 23. Otherwise irregular.',
    hypothesis='Returning velocity predicts the refined contact regime in at least '
               '90% of refinement-stable cells. Zero drive at lift in every case.',
    minimum_coverage=.75, minimum_agreement=.90,
    scope='Ideal fixed string, step onset, local Coulomb law. The prescribed source '
          'provides only dimensionless bridge-input harmonic shares. No improvement '
          'claim for its spectrum, no inferred slip labels or acoustic validation.')


@dataclass(frozen=True)
class BowDrive:
    normal_n: float
    speed_m_s: float
    bridge_fraction: float


@dataclass(frozen=True)
class SlipTrace:
    bridge_n: np.ndarray
    relative_m_s: np.ndarray
    tangential_n: np.ndarray


def classify(releases):
    count = sum(releases)
    if count < 11:
        return 'no sustained onset'
    if 19 <= count <= 23 and releases.count(1) >= 18:
        return 'one'
    return 'multiple' if count > 23 else 'irregular'


def shares(coefficients):
    powers = np.abs(coefficients[:8])**2
    return (powers/powers.sum()).tolist() if powers.sum() > 1e-24 else None


def measure(trace, period):
    first, last = PROTOCOL['measured_cycles']
    window = slice((first-1)*period, last*period)
    for signal in (trace.bridge_n, trace.relative_m_s, trace.tangential_n):
        require(signal.shape == (31*period,) and np.isfinite(signal).all(),
                'Inconclusive. Missing or invalid bow trace')
    sliding = np.abs(trace.relative_m_s) > 1e-9
    starts = sliding & ~np.roll(sliding, 1)
    counts = starts[window].reshape(-1, period).sum(axis=1).tolist()
    bridge = trace.bridge_n[window]
    spectrum = np.fft.rfft(bridge)/len(bridge)
    return dict(regime=classify(counts), releases=counts,
                bridge_rms_n=float(np.sqrt(np.mean(bridge**2))),
                harmonic_shares=shares(spectrum[len(counts)::len(counts)]),
                lift_peak_n=float(np.max(np.abs(trace.tangential_n[last*period:]))))


class StringGrid:
    """Unit Courant displacement grid. Store displacement divided by dt."""
    implementation_id = 'submediant.fixed-string-centered-contact-v1'

    def solve(self, drives, period):
        p = PROTOCOL
        impedance = p['impedance_ns_m']
        rows = np.arange(len(drives))
        contact = (rows, np.array([round(period*d.bridge_fraction/2) for d in drives]))
        speed = np.array([d.speed_m_s for d in drives])
        normal = np.array([d.normal_n for d in drives])
        previous = np.zeros((len(drives), period//2+1))
        current = previous.copy()
        traces = np.empty((len(drives), 3, period*31))
        for i in range(period*31):
            # Fixed endpoints. A force impulse adds F/Z to the scaled displacement.
            nxt = np.zeros_like(current)
            nxt[:, 1:-1] = current[:, :-2]+current[:, 2:]-previous[:, 1:-1]
            mismatch = speed-(nxt[contact]-previous[contact])/2
            demand = 2*impedance*mismatch
            if i == period*30:
                normal.fill(0.)
            reaction = np.where(abs(demand) <= normal*p['static_coefficient'], demand,
                                np.sign(demand)*normal*p['sliding_coefficient'])
            nxt[contact] += reaction/impedance
            traces[:, 0, i] = impedance*current[:, 1]
            traces[:, 1, i] = speed-(nxt[contact]-previous[contact])/2
            traces[:, 2, i] = reaction
            previous, current = current, nxt
        return [SlipTrace(*row) for row in traces]


@dataclass(frozen=True)
class ArcoControl:
    bow: BowTechnique = BowTechnique()


class SlipMeasurement:
    def __init__(self, grid: StringGrid, prescribed: PhysicsHarmonicFactory):
        self.grid, self.prescribed = grid, prescribed

    def baseline(self):
        p = PROTOCOL
        drives = [BowDrive(*values) for values in product(
            p['normal_n'], p['speed_m_s'], p['bridge_fraction'])]
        references = [[measure(trace, steps) for trace in self.grid.solve(drives, steps)]
                      for steps in p['reference_steps']]
        cases = []
        for drive, coarse, fine in zip(drives, *references, strict=True):
            model = replace(scratch_model('cello'), bow_fraction=drive.bridge_fraction)
            instrument = definition(model)
            source = self.prescribed.create(instrument, instrument.strings[-1])
            _, weights = source.weights(ArcoControl())
            original = dict(regime=None, harmonic_shares=shares(weights), model=model.identity)
            cases.append(dict(drive=asdict(drive), prescribed=original, coarse=coarse,
                              refined=fine, stable=coarse['regime'] == fine['regime']))
        return dict(protocol=p, prescribed=self.prescribed.implementation_id,
                    reference=self.grid.implementation_id, cases=cases,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class SlipStudyConfig:
    def get_slip_options(self): return ContinuousBowedOptions(portamento_frames=288)

    def get_slip_prescribed_class(self): return PhysicsHarmonicFactory

    def get_string_grid_class(self): return StringGrid

    def get_slip_measurement_class(self): return SlipMeasurement

    def get_slip_solver_class(self):
        from .luthier_slip_trial import ReturningBow
        return ReturningBow

    def get_slip_trial_class(self):
        from .luthier_slip_trial import SlipTrial
        return SlipTrial

    def configure_slip(self):
        from .luthier_slip_trial import ReturningBow, SlipTrial
        self.register_instance(ContinuousBowedOptions, self.get_slip_options())
        self.register(PhysicsHarmonicFactory, self.get_slip_prescribed_class(), singleton=True)
        self.register(StringGrid, self.get_string_grid_class(), singleton=True)
        self.register(SlipMeasurement, self.get_slip_measurement_class(), singleton=True)
        self.register(ReturningBow, self.get_slip_solver_class(), singleton=True)
        self.register(SlipTrial, self.get_slip_trial_class(), singleton=True)
