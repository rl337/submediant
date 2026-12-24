"""Frozen L2-F01 mechanical comparisons. Inputs are synthetic, no recording claims."""
from dataclasses import dataclass
from pathlib import Path
from hashlib import sha256
import numpy as np

from . import guitar_candidate
from .component_model import RATE
from .guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from .performance_model import Note


@dataclass(frozen=True)
class FamilyProtocol:
    """Register comparisons before implementing alternative mechanisms."""
    version: str = 'L2-F01'
    pickup: str = 'Keep open coefficient parity and reduce fretted aperture RMS error below 1e-10'
    condition: str = 'At half loss wear shorten fundamental T60 on every string while preserving mint parity'
    bridge: str = 'Keep reciprocal transfer and pole error below 1e-7 Hz for the mixed 220 and 800 Hz pair'
    control: str = 'Compare the current implicit midpoint with an exact linear step on the same network'
    spring_n_m: float = 120.
    seed: int = 17


def pole_error(generator, transition):
    """Worst frequency displacement between continuous and discrete eigenvalues."""
    physical = np.sort(np.linalg.eigvals(generator).imag)
    sampled = np.sort(np.angle(np.linalg.eigvals(transition))*RATE)
    return float(np.max(abs(physical-sampled))/(2*np.pi))


def fixture():
    """Mixed-register version of the original Luthier2 three-mode bridge probe."""
    mass = np.diag([.003, .003, .04, .025, .02])
    ports = np.column_stack((np.eye(2), -np.ones((2, 3))))
    stiffness = mass@np.diag((2*np.pi*np.array([220.,800.,225.,360.,800.]))**2)
    stiffness += FamilyProtocol.spring_n_m*ports.T@ports
    damping = mass@np.diag([6.,6.,45.,65.,90.])
    return mass, stiffness, damping


def generator(mass, stiffness, damping):
    eye = np.eye(len(mass))
    return np.block([[np.zeros_like(eye), eye],
                     [-np.linalg.solve(mass, stiffness), -np.linalg.solve(mass, damping)]])


class FamilyMeasurement:
    """Evaluate compiler observations on frozen guitar cases and the mixed bridge."""

    def __init__(self, compiler: GuitarPhysicsCompiler):
        self.compiler = compiler

    def pickup(self, modes):
        model = GuitarPhysicsModel()
        rows = []
        for index, opening in enumerate(model.tuning, 1):
            for fret in (0, 5, 12):
                note = Note('probe', 0, 100, opening+fret, .5, f'string-{index}')
                observed = modes(model, note)
                nominal = self.compiler.modes(model, note.pitch)
                n = np.array([m.harmonic for m in nominal])
                scale = 2**(fret/12)
                q, width = model.pickup_fraction*scale, model.pickup_width*scale
                # Numerical average over the pickup using independent Gauss quadrature.
                x, w = np.polynomial.legendre.leggauss(24)
                aperture = np.sin(np.pi*n[:,None]*(q+x*width/2))@w/2
                pluck = model.pluck_fraction
                triangle = 2*np.sin(np.pi*n*pluck)/((np.pi*n)**2*pluck*(1-pluck))
                omega = 2*np.pi*np.array([m.frequency_hz for m in nominal])
                gamma = np.array([m.gamma for m in nominal])
                expected = -triangle*aperture*(omega+gamma**2/omega)/omega[0]*model.output_scale
                error = np.array([m.velocity_coefficient for m in observed])-expected
                rows.append(dict(string=index, fret=fret, rms=float(np.sqrt(np.mean(error**2))),
                                 nominal_parity=observed == nominal,
                                 t60=float(np.log(1000)/observed[0].gamma)))
        return rows

    def baseline(self):
        from dataclasses import asdict
        a = generator(*fixture())
        eye = np.eye(len(a))
        midpoint = np.linalg.solve(eye-a/(2*RATE), eye+a/(2*RATE))
        return dict(protocol=asdict(FamilyProtocol()), rate=RATE,
                    source_sha256=sha256(Path(guitar_candidate.__file__).read_bytes()).hexdigest(),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    pickup=self.pickup(lambda model,note: self.compiler.modes(model,note.pitch)),
                    pole_error_hz=pole_error(a, midpoint))
