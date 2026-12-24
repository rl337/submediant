"""WIND01. Frozen complex pressure/volume-flow comparison at the cylinder inlet."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from .component_model import require


@dataclass(frozen=True)
class Cylinder:
    length_m: float
    radius_m: float

    @property
    def impedance(self):
        return 1.2 * 344 / (math.pi * self.radius_m**2)


CASES = (Cylinder(.43, .008), Cylinder(.43, .016), Cylinder(.5375, .008))
HZ = np.arange(20, 1101, dtype=float)
PROTOCOL = dict(
    id='WIND01-v1', hypothesis='A loaded transfer matrix preserves the analytic complex '
    'input impedance, including quarter magnitude for doubled radius and 0.8 peak '
    'frequencies for 25% more length. Explicit Cartesian and polar columns agree.',
    reference='Local analytic reflected plane wave, own synthetic data, binary64 roundoff only',
    units='Pa s/m^3 at inlet, inward flow, exp(+i omega t), unnormalized',
    speed_m_s=344, density_kg_m3=1.2, reflection=-.8, frequency_hz=[20, 1100, 1],
    preparation='Identical frequency grid, no interpolation, smoothing, gain or alignment',
    max_complex_error=1e-6, max_phase_rad=1e-12, max_ratio_error=1e-12,
    rule='Every point and control passes, identical strict interior peaks, ambiguous columns rejected',
)


class ImpedanceReader:
    """One whitespace row per frequency, absolute SI only. Never guess column meanings."""
    def read(self, text, columns):
        require(columns in ('real-imag', 'magnitude-deg', 'magnitude-rad'),
                'Explicit impedance columns required')
        data = np.array([line.split() for line in text.splitlines() if line.strip()], float)
        require(data.ndim == 2 and data.shape[1] == 3 and np.isfinite(data).all(),
                'Expected three finite columns')
        hz, a, b = data.T
        require(hz[0] > 0 and np.all(np.diff(hz) > 0), 'Expected increasing positive Hz')
        if columns == 'real-imag':
            return hz, a + 1j*b
        require(np.all(a >= 0), 'Negative magnitude')
        return hz, a * np.exp(1j * (np.deg2rad(b) if columns == 'magnitude-deg' else b))


def peaks(z):
    a = abs(z)
    return HZ[1:-1][(a[1:-1] > a[:-2]) & (a[1:-1] > a[2:])].tolist()


def reference(tube):
    r = -.8 * np.exp(-4j * np.pi * HZ * tube.length_m / 344)
    return tube.impedance * (1+r) / (1-r)


def metrics(z, target):
    require(z.shape == HZ.shape and np.isfinite(z).all(), 'Invalid impedance response')
    return dict(peaks_hz=peaks(z), max_complex_error=float(max(abs(z-target))),
                max_phase_rad=float(max(abs(np.angle(z * target.conj())))))


class BoreMeasurement:
    def __init__(self, reader: ImpedanceReader):
        self.reader = reader

    def baseline(self):
        cases = []
        for tube in CASES:
            z = reference(tube)
            cases.append(dict(inputs=asdict(tube), target_sha256=sha256(z.astype('<c16').tobytes()).hexdigest(),
                              real=z.real.tolist(), imag=z.imag.tolist(), **metrics(z, z)))
        return dict(protocol=PROTOCOL, measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation='analytic-round-trip-v1', cases=cases)


class BoreStudyConfig:
    def get_bore_measurement_class(self): return BoreMeasurement
    def get_impedance_reader_class(self): return ImpedanceReader

    def get_bore_solver_class(self):
        from .luthier_bore_trial import BoreSolver
        return BoreSolver

    def get_bore_trial_class(self):
        from .luthier_bore_trial import BoreTrial
        return BoreTrial

    def configure_bore(self):
        from .luthier_bore_trial import BoreSolver, BoreTrial
        self.register(ImpedanceReader, self.get_impedance_reader_class(), singleton=True)
        self.register(BoreMeasurement, self.get_bore_measurement_class(), singleton=True)
        self.register(BoreSolver, self.get_bore_solver_class(), singleton=True)
        self.register(BoreTrial, self.get_bore_trial_class(), singleton=True)
