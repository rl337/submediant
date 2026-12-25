"""WIND04/P14a and P66. Independent nodal and first-return references."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bore_study import Cylinder
from .luthier_holes_study import FingeredBore, digest
from .luthier_holes_trial import HolesSolver

HZ = np.arange(50.125, 2400, .5)
TUBE = Cylinder(.43, .008)
PROTOCOL = dict(
    id='WIND04-v1', hypothesis='Variable section areas, parallel aperture paths and reed '
    'compliance recover the complex extrema and vent suppression lost under binary fingering.',
    grid_hz=[50.125, 2399.625, .5], speed_m_s=344., density_kg_m3=1.2,
    drive='Unit inward flow at inlet, exp(+i omega t), Pa s/m^3. Foot Zc/9.',
    reference='Independent nodal solve. Local synthetic inputs. First two strict maxima and '
    'minima by frequency. Half-bin uncertainty 0.25 Hz.',
    rule='All relative complex L2 errors <=1e-8, every extremum within one bin and '
    'complex value within 1e-7 relative. Reduce worst error over binary AIR01. '
    'Each vent, taper and reed factor must change at least one peak level by >0.1 dB.',
    pulse='Separate matched 343 m/s line at 48 kHz. Unit Pa incident impulse. '
    'Moving the branch by 0.10 m must shift first return by 28 +/-1 frames. '
    'Pressure and normalized branch flow within 1e-12. Zero opening gives no return.')


@dataclass(frozen=True)
class Vent:
    opening: float
    taper: float
    compliance_m3_pa: float
    middle_open: bool

    def bore(self):
        return FingeredBore(TUBE, (.075, .22, .28, .34),
                            (self.opening >= .5, True, self.middle_open, True))

    def areas(self):
        return np.linspace(1., 1.+self.taper, 5)**2

    def openings(self):
        return [self.opening, 1., float(self.middle_open), 1.]


def reference(case):
    bore = case.bore()
    k = 2*np.pi*HZ/344
    y = np.zeros((len(k), 6, 6), complex)
    for i, length in enumerate(np.diff([0., *bore.positions_m, TUBE.length_m])):
        phase = k*length
        area = case.areas()[i]
        y[:, i, i] -= 1j*area/np.tan(phase)
        y[:, i+1, i+1] -= 1j*area/np.tan(phase)
        y[:, i, i+1] = y[:, i+1, i] = 1j*area/np.sin(phase)
    for i, fraction in enumerate(case.openings(), 1):
        t = np.tan(k*bore.chimney_m)
        y[:, i, i] += 1j*(bore.radius_m/TUBE.radius_m)**2*((1-fraction)*t-fraction/t)
    y[:, -1, -1] += 9*case.areas()[-1]
    y[:, 0, 0] += 2j*np.pi*HZ*case.compliance_m3_pa*TUBE.impedance
    drive = np.zeros((len(k), 6, 1))
    drive[:, 0, 0] = TUBE.impedance
    return np.linalg.solve(y, drive)[:, 0, 0]


def extrema(z):
    require(z.shape == HZ.shape and np.isfinite(z).all(), 'Invalid vent response')
    result = []
    for sign in (1, -1):
        a = sign*abs(z)
        indices = np.flatnonzero((a[1:-1] > a[:-2]) & (a[1:-1] > a[2:]))[:2]+1
        require(len(indices)==2, 'Inconclusive. Unresolved extrema')
        result.extend([[float(HZ[i]), float(z[i].real), float(z[i].imag)] for i in indices])
    return result


def score(z, target):
    return dict(extrema=extrema(z), sha256=digest(z),
                error=float(np.linalg.norm(z-target)/np.linalg.norm(target)))


class VentMeasurement:
    def __init__(self, binary: HolesSolver):
        self.binary = binary

    def baseline(self):
        cases = []
        for args in product((0., .25, 1.), (0., .5), (0., 5e-11), (False, True)):
            case = Vent(*args)
            target = reference(case)
            p, u = self.binary.inlet(case.bore(), HZ, TUBE.impedance/9)
            cases.append(dict(inputs=asdict(case), target=extrema(target),
                              reference_sha256=digest(target), before=score(p/u, target)))
        pulses = []
        for distance, area in product((.1, .2), (0., .125, .25)):
            # Matched junction, normalized by the main line characteristic impedance.
            pulses.append(dict(distance_m=distance, side_area_ratio=area,
                               frame=round(2*distance*48000/343) if area else None,
                               reflection=-area/(2+area), branch_flow=2*area/(2+area),
                               bypass=dict(frame=None, reflection=0., branch_flow=0.)))
        return dict(protocol=PROTOCOL, implementation=self.binary.implementation_id,
                    cases=cases, pulses=pulses, measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class VentStudyConfig:
    def get_vent_measurement_class(self): return VentMeasurement
    def get_vent_solver_class(self):
        from .luthier_vent_trial import VentSolver
        return VentSolver

    def get_vent_trial_class(self):
        from .luthier_vent_trial import VentTrial
        return VentTrial

    def configure_vent(self):
        from .luthier_vent_trial import VentSolver, VentTrial
        self.register(VentMeasurement, self.get_vent_measurement_class(), singleton=True)
        self.register(VentSolver, self.get_vent_solver_class(), singleton=True)
        self.register(VentTrial, self.get_vent_trial_class(), singleton=True)
