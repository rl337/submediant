"""HIT06. Pressure feedback versus prescribed drive in a one-mode bar and tube."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require


PROTOCOL = dict(id='HIT06-v1', hypothesis='Reciprocal loading resolves the split and both decay rates.',
                reference='Local Schur-complement impedance and quartic characteristic roots',
                grid_hz=[370, 510, .125], peak_relative=.01, decay_relative=.05,
                response_relative=1e-9, rule='All cases pass. Restore the bare bar at zero coupling.')


@dataclass(frozen=True)
class BarTube:
    tube_hz: float
    coupling: float = .08
    bar_hz: float = 440.
    bar_kg: float = .05
    tube_kg: float = .002
    bar_loss_s: float = 12.
    tube_loss_s: float = 44.

    @property
    def spring(self):
        return self.coupling * (2*np.pi)**2 * self.tube_hz*self.bar_hz*np.sqrt(self.bar_kg*self.tube_kg)


def grid():
    lo, hi, step = PROTOCOL['grid_hz']
    return np.arange(lo, hi+step, step)


def peaks(curve):
    mag = abs(curve)
    return grid()[1:-1][(mag[1:-1] > mag[:-2]) & (mag[1:-1] > mag[2:])].tolist()


def impedance(case):
    """Velocity per unit bar force and receiver velocity per unit bar force."""
    bar = np.array([1., case.bar_loss_s, (2*np.pi*case.bar_hz)**2])*case.bar_kg
    tube = np.array([1., case.tube_loss_s, (2*np.pi*case.tube_hz)**2])*case.tube_kg
    s = 2j*np.pi*grid()
    a, b = np.polyval(bar, s), np.polyval(tube, s)
    bare = s/a
    driven = case.spring*bare/b
    coupled = s/(a-case.spring**2/b)
    poly = np.convolve(bar, tube)
    poly[-1] -= case.spring**2
    roots = sorted((z for z in np.roots(poly) if z.imag > 0), key=lambda z: z.imag)
    return bare, driven, coupled, [-float(z.real) for z in roots]


class ResonatorMeasurement:
    def baseline(self):
        rows = []
        for c in [BarTube(f) for f in (410., 425., 440., 455., 470.)] + [BarTube(440., 0.)]:
            bar, tube, target, decay = impedance(c)
            observed = peaks(target)
            require(len(observed) == (2 if c.coupling else 1) and len(decay) == 2
                    and min(decay) > 0, 'Unresolved reference peaks')
            rows.append(dict(case=asdict(c), bare_peaks_hz=peaks(bar), one_way_peaks_hz=peaks(bar),
                             tube_peak_m_s_n=float(max(abs(tube))), bar_decay_s_inv=c.bar_loss_s/2,
                             relative_error=float(np.linalg.norm(bar-target)/np.linalg.norm(target)),
                             target_peaks_hz=observed, target_decay_s_inv=decay,
                             target_sha256=sha256(target.astype('<c16').tobytes()).hexdigest()))
        return dict(protocol=PROTOCOL, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ResonatorStudyConfig:
    def get_resonator_measurement_class(self): return ResonatorMeasurement

    def get_resonator_solver_class(self):
        from .luthier_resonator_trial import TubeSolver
        return TubeSolver

    def get_resonator_trial_class(self):
        from .luthier_resonator_trial import ResonatorTrial
        return ResonatorTrial

    def configure_resonator(self):
        from .luthier_resonator_trial import ResonatorTrial, TubeSolver
        self.register(ResonatorMeasurement, self.get_resonator_measurement_class(), singleton=True)
        self.register(TubeSolver, self.get_resonator_solver_class(), singleton=True)
        self.register(ResonatorTrial, self.get_resonator_trial_class(), singleton=True)
