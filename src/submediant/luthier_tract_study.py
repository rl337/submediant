"""AIR07. Compare oral-only resonances with a branched pressure network."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bore_study import Cylinder


@dataclass(frozen=True)
class Tract:
    upstream_m: float
    outlet_m: float
    velum_mm2: int
    radius_m: float = .008
    cavity_m3: float = .000055
    neck_m: float = .012

    @property
    def tube(self):
        return Cylinder(self.upstream_m + self.outlet_m, self.radius_m)


HZ = np.arange(150.125, 820, .25)
CASES = tuple(Tract(start, end, area) for start, end in
              ((.075, .095), (.075, .43), (.105, .43)) for area in (0, 15, 45, 95))
PROTOCOL = dict(
    id='AIR07-v1', hypothesis='A side cavity shifts the oral flow notch upward with area '
    'under identical broadband flow, also upstream of a fixed drone.',
    reference='Local nodal solve in SI. Unit glottal flow, open outlet load Z/3, neck loss Z/200',
    speed_m_s=344, density_kg_m3=1.2, grid_hz=[150.125, 819.875, .25],
    uncertainty='Minimum bin within the band, resolution 0.25 Hz. Retain boundary minima as misses.',
    rule='Require complex relative L2 <= 1e-9 in all cases and unchanged closed response. '
    'For each open case require interior minimum within 0.25 Hz, strictly lower frequency '
    'error than oral-only and increasing minimum frequency with area in each geometry.')


def oral_only(case):
    theta = 2*np.pi*HZ*case.tube.length_m/344
    return 1/(np.cos(theta)+1j*np.sin(theta)/3)


def reference(case):
    """Solve pressure at glottis, branch, outlet and cavity under unit inlet flow."""
    w = 2*np.pi*HZ
    z = case.tube.impedance
    y = np.zeros((len(w), 4, 4), complex)
    for i, distance in enumerate((case.upstream_m, case.outlet_m)):
        angle = w*distance/344
        y[:, i, i] -= 1j/(z*np.tan(angle))
        y[:, i+1, i+1] -= 1j/(z*np.tan(angle))
        y[:, i, i+1] = y[:, i+1, i] = 1j/(z*np.sin(angle))
    y[:, 2, 2] += 3/z
    y[:, 3, 3] = 1j*w*case.cavity_m3/(1.2*344**2)
    if case.velum_mm2:
        neck = 1/(z/200+1j*w*1.2*case.neck_m/(case.velum_mm2*1e-6))
        y[:, 1, 1] += neck
        y[:, 3, 3] += neck
        y[:, 1, 3] = y[:, 3, 1] = -neck
    p = np.linalg.solve(y, np.array([1., 0., 0., 0.]))
    return p[:, 2]*3/z


def score(flow, target):
    require(np.isfinite(flow).all() and flow.shape == HZ.shape, 'Invalid outlet flow')
    i = int(np.argmin(abs(flow)))
    j = int(np.argmin(abs(target)))
    return dict(min_hz=float(HZ[i]), interior=0 < i < len(HZ)-1, minimum=float(abs(flow[i])),
                reference_hz=float(HZ[j]), min_error_hz=float(abs(HZ[i]-HZ[j])),
                relative_l2=float(np.linalg.norm(flow-target)/np.linalg.norm(target)))


class TractMeasurement:
    def baseline(self):
        rows = []
        for case in CASES:
            ref = reference(case)
            metrics = score(oral_only(case), ref)
            if case.velum_mm2:
                require(HZ[0] < metrics['reference_hz'] < HZ[-1], 'Missing nasal notch')
            else:
                require(metrics['relative_l2'] < 1e-9, 'Invalid oral control')
            rows.append(dict(geometry=asdict(case), control=metrics,
                             target_sha256=sha256(ref.tobytes()).hexdigest()))
        return dict(protocol=PROTOCOL, cases=rows, implementation='oral-resonances-only-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class TractStudyConfig:
    def get_tract_measurement_class(self): return TractMeasurement

    def get_tract_solver_class(self):
        from .luthier_tract_trial import TractSolver
        return TractSolver

    def get_tract_trial_class(self):
        from .luthier_tract_trial import TractTrial
        return TractTrial

    def configure_tract(self):
        from .luthier_tract_trial import TractSolver, TractTrial
        self.register(TractMeasurement, self.get_tract_measurement_class(), singleton=True)
        self.register(TractSolver, self.get_tract_solver_class(), singleton=True)
        self.register(TractTrial, self.get_tract_trial_class(), singleton=True)
