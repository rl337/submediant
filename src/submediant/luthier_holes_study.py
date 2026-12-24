"""AIR01. Match only the first impedance peak, then hold out the next four."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bore_study import Cylinder
from .luthier_bore_trial import BoreSolver


@dataclass(frozen=True)
class FingeredBore:
    tube: Cylinder
    positions_m: tuple
    opened: tuple
    radius_m: float = .004
    chimney_m: float = .015


CASES = tuple(FingeredBore(Cylinder(.43, .008), (.22, .28, .34), state)
              for state in ((True, True, True), (False, False, False), (True, False, True)))
HZ = np.arange(20.125, 3200, .25)
PROTOCOL = dict(
    id='AIR01-v1', hypothesis='Explicit chimney branches reduce mean absolute cents error '
    'on peaks 2-5 in each fingering without increasing first peak error.',
    units='Pa s/m^3 at inlet, unit inward flow, exp(+i omega t), metres',
    reference='Own synthetic nodal admittance solution. No external data.',
    speed_m_s=344, density_kg_m3=1.2, foot_load='characteristic impedance / 9',
    grid_hz=[20.125, 3199.875, .25], uncertainty='Grid maxima, half-bin resolution 0.125 Hz',
    alignment='First five strict magnitude maxima in ascending frequency. No smoothing.',
    rule='Every fingering passes, complex relative L2 error <= 1e-9, first three ideal '
    'open-open and closed-open frequencies within 1 percent.'
)


def target(case):
    """Solve all nodal pressures simultaneously by summing outward branch flows."""
    k = 2*np.pi*HZ/344
    nodes = [0., *case.positions_m, case.tube.length_m]
    y = np.zeros((len(k), len(nodes), len(nodes)), complex)
    for i, length in enumerate(np.diff(nodes)):
        y[:, i, i] -= 1j/np.tan(k*length)
        y[:, i+1, i+1] -= 1j/np.tan(k*length)
        y[:, i, i+1] = y[:, i+1, i] = 1j/np.sin(k*length)
    for i, opened in enumerate(case.opened, 1):
        tangent = np.tan(k*case.chimney_m)
        y[:, i, i] += 1j*(case.radius_m/case.tube.radius_m)**2 * (
            -1/tangent if opened else tangent)
    y[:, -1, -1] += 9
    drive = np.zeros((len(k), len(nodes), 1))
    drive[:, 0, 0] = case.tube.impedance
    return np.linalg.solve(y, drive)[:, 0, 0]


def peaks(z):
    require(z.shape == HZ.shape and np.isfinite(z).all(), 'Invalid impedance')
    a = abs(z)
    p = HZ[1:-1][(a[1:-1] > a[:-2]) & (a[1:-1] > a[2:])][:5]
    require(len(p) == 5, 'Insufficient resonances')
    return p


def score(z, ref):
    p = peaks(z)
    cents = 1200*np.log2(p/peaks(ref))
    return dict(peaks_hz=p.tolist(), cents=cents.tolist(), first_abs=float(abs(cents[0])),
                held_mae=float(np.mean(abs(cents[1:]))),
                relative_l2=float(np.linalg.norm(z-ref)/np.linalg.norm(ref)))


def digest(z):
    return sha256(z.astype('<c16').tobytes()).hexdigest()


class HolesMeasurement:
    def __init__(self, solver: BoreSolver):
        self.solver = solver

    def baseline(self):
        cases = []
        for case in CASES:
            ref = target(case)
            length = 344/(4*peaks(ref)[0])
            z = self.solver.solve(Cylinder(length, case.tube.radius_m), HZ)
            cases.append(dict(inputs=asdict(case), target_sha256=digest(ref),
                              target_peaks_hz=peaks(ref).tolist(), length_m=float(length),
                              baseline_sha256=digest(z), baseline=score(z, ref)))
        return dict(protocol=PROTOCOL, cases=cases, implementation=self.solver.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    wind01_sha256=sha256(Path(__file__).with_name('luthier_bore_trial.py').read_bytes()).hexdigest())


class HolesStudyConfig:
    def get_holes_measurement_class(self): return HolesMeasurement

    def get_holes_solver_class(self):
        from .luthier_holes_trial import HolesSolver
        return HolesSolver

    def get_holes_trial_class(self):
        from .luthier_holes_trial import HolesTrial
        return HolesTrial

    def configure_holes(self):
        from .luthier_holes_trial import HolesSolver, HolesTrial
        self.register(HolesMeasurement, self.get_holes_measurement_class(), singleton=True)
        self.register(HolesSolver, self.get_holes_solver_class(), singleton=True)
        self.register(HolesTrial, self.get_holes_trial_class(), singleton=True)
