"""L2-H01. Measure integration accuracy on a fixed, reflection-free contact."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from . import piano_hammer
from .component_model import RATE
from .piano_hammer import PianoHammer


PROTOCOL = dict(
    id='L2-H01-v1',
    hypothesis='Explicit midpoint at 96 kHz halves relative force error in every case '
               'with absolute relative impulse error at most 0.0001.',
    frequencies_hz=[130., 330., 880., 1560.], velocities=[.3, .8],
    observation_rate_hz=RATE, integration_rate_hz=4*RATE, bins=342,
    reference='DOP853 integrated impulse per complete bin, default unshifted hammer, no reflections',
    maximum_force_error_ratio=.5, maximum_impulse_error=.0001)


def reference(hammer, hz, velocity, tolerance=1e-11):
    """Integrate continuous contact and impulse, then difference at bin edges."""
    mass, stiffness = hammer.effective_parameters(hz)
    impedance = hammer.tension_n/(2*hammer.speaking_length(hz)*hz)

    def derivative(time, state):
        compression, speed, _ = state
        force = stiffness*max(0., compression)**hammer.felt_exponent
        return speed-force/(2*impedance), -force/mass, force

    edges = np.arange(PROTOCOL['bins']+1)/RATE
    solution = solve_ivp(derivative, (0., edges[-1]), (0., .25+3.7*velocity, 0.),
                         method='DOP853', t_eval=edges, rtol=tolerance, atol=tolerance*1e-4)
    if not solution.success:
        raise ArithmeticError(solution.message)
    return np.diff(solution.y[2])*RATE


def measure(force, target):
    """Mean force in N per bin. Zero after release. Ignore the partial last bin."""
    bins = PROTOCOL['bins']
    force = np.asarray(force, dtype=float)
    if force.ndim != 1 or not np.isfinite(force).all() or not force.size:
        raise ValueError('Invalid force trace')
    sampled = np.pad(force[:bins], (0, max(0, bins-len(force))))
    return dict(force_error=float(np.linalg.norm(sampled-target)/np.linalg.norm(target)),
                impulse_error=abs(float(sampled.sum()/target.sum()-1)),
                sample_sha256=sha256(sampled.astype('<f8').tobytes()).hexdigest())


class HammerStudy:
    """Provide baseline evidence for the bounded L2-H01 study via LuthierConfig."""

    def baseline(self):
        hammer = PianoHammer()
        rows = []
        for hz in PROTOCOL['frequencies_hz']:
            for velocity in PROTOCOL['velocities']:
                target = reference(hammer, hz, velocity)
                check = measure(reference(hammer, hz, velocity, 1e-12), target)
                if max(check['force_error'], check['impulse_error']) > 1e-7:
                    raise ArithmeticError('Reference convergence failed')
                force = hammer.contact_force_newtons(hz, velocity, False)
                rows.append(dict(hz=hz, velocity=velocity, **measure(force, target)))
        return dict(protocol=PROTOCOL, cases=rows,
                    hammer_sha256=sha256(Path(piano_hammer.__file__).read_bytes()).hexdigest(),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
