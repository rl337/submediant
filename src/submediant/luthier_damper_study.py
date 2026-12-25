"""HIT05. Four local modal decays under steady fractional damper contact."""
from dataclasses import asdict, dataclass
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import RATE, require
from .piano_action import damper_contact


PROTOCOL = dict(id='HIT05-v1', frames=1200, rate_hz=RATE, mass_kg=.003,
                frequencies_hz=[110.,220.,330.,440.], free_per_s=[1.5,2.,2.5,3.],
                resistance_ns_m=.06, hypothesis='A localized pad predicts all four partial rates '
                'within 5% for each held pedal position and preserves no-pad rates within 1e-6/s.',
                rule='Require lower mean absolute error in every engaged case. '
                'Reference refinement must change rates by less than .001/s.',
                reference='Local DOP853 integration of a massless viscous pad returning point force.')


@dataclass(frozen=True)
class Pad:
    position: float
    pedal: float

    @property
    def shape(self):
        return np.sin(np.pi*self.position*np.arange(1,5))


def rates(displacement, velocity):
    # Each column is an independent probe struck on one partial. Read the
    # energy remaining in the launched partial, excluding transferred energy.
    omega = 2*np.pi*np.array(PROTOCOL['frequencies_hz'])
    fraction = np.diag(velocity)**2+(omega*np.diag(displacement))**2
    require(np.all((fraction > 0) & (fraction < 1)), 'Invalid release energy')
    return -.5*np.log(fraction)*RATE/PROTOCOL['frames']


@lru_cache(maxsize=16)
def reference(pad, step):
    omega = 2*np.pi*np.array(PROTOCOL['frequencies_hz'])
    free = np.array(PROTOCOL['free_per_s'])
    duration = PROTOCOL['frames']/RATE
    shape = pad.shape
    def derivative(t, state):
        q, v = state.reshape(2,4,4)
        force = -.06*(1-pad.pedal)*(shape @ v)
        a = -(omega[:,None]**2*q + 2*free[:,None]*v) + np.outer(shape,force)/.003
        return np.stack((v,a)).ravel()
    x = np.vstack((np.zeros((4,4)),np.eye(4)))
    solution = solve_ivp(derivative,(0.,duration),x.ravel(),method='DOP853',
                         rtol=1e-9,atol=1e-13,max_step=step,t_eval=[duration])
    require(solution.success, 'Unresolved pedal reference')
    return tuple(rates(*solution.y[:,-1].reshape(2,4,4)))


class DamperMeasurement:
    def baseline(self):
        rows = []
        for position in (.5,.25,.125):
            for pedal in (1.,.5,0.):
                pad = Pad(position,pedal)
                coarse, fine = [np.array(reference(pad,step)) for step in (.00025,.000125)]
                error = float(np.max(abs(coarse-fine)))
                require(error<.001, 'Inconclusive. Unresolved decay')
                free = np.array(reference(Pad(position,1.),.000125))
                # Native scalar envelope convention extrapolated to a held fraction.
                level = float(damper_contact(1,0)[0])*(1-pedal)
                scalar = free+level*.06/(2*.003)
                rows.append(dict(pad=asdict(pad), reference_per_s=fine.tolist(),
                                 scalar_per_s=scalar.tolist(), uncertainty_per_s=error))
        return dict(protocol=PROTOCOL, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class DamperStudyConfig:
    def get_damper_measurement_class(self): return DamperMeasurement

    def get_damper_solver_class(self):
        from .luthier_damper_trial import DamperSolver
        return DamperSolver

    def get_damper_trial_class(self):
        from .luthier_damper_trial import DamperTrial
        return DamperTrial

    def configure_damper(self):
        from .luthier_damper_trial import DamperSolver, DamperTrial
        self.register(DamperMeasurement, self.get_damper_measurement_class(), singleton=True)
        self.register(DamperSolver, self.get_damper_solver_class(), singleton=True)
        self.register(DamperTrial, self.get_damper_trial_class(), singleton=True)
