"""MOVE09. Independent adaptive integration of a prescribed pedal and loaded head."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import tau
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import RATE, require


PROTOCOL = dict(
    id='MOVE09-v1', rate_hz=RATE, head_mass_kg=.06, head_hz=65., damping_per_s=6.,
    pad_n_m=2000., first_speed_m_s=2., ratio=3., depth_m=.002, rest_m=-.024,
    rise_ms=[26, 40], hold_ms=[0, 16], residual_ms=24, max_frames=2,
    max_motion_error_m_s=.0001, max_energy_error_j=1e-6,
    hypothesis='At matched speed a buried beater prolongs contact and delays the next '
               'strike. The faster heel-up recovery shortens return and strike latency.',
    rule='Meet timing, motion and energy bounds at both rates in every case. Reduce '
         'summed latency error versus a fixed released trajectory. Both orderings hold '
         'within matched pairs. Require greater residual energy with the buried beater.',
    reference='Local prescribed footboard motion and DOP853 head. No human data.')


@dataclass(frozen=True)
class Kick:
    heel_up: bool
    buried: bool

    @property
    def lift_s(self):
        return .026 if self.heel_up else .040

    @property
    def release_s(self):
        return .018 if self.buried else .002

    def board_m(self, t):
        # The board bottoms at 2 ms and returns to rest before the second drive.
        retreat = max(0., t-self.release_s)
        if t < .002:
            tip = 2*t-500*t*t
        elif retreat <= self.lift_s:
            u = retreat/self.lift_s
            tip = .002-.026*u*u*(3-2*u)
        else:
            forward = retreat-self.lift_s
            tip = -.024+forward*forward/.024
        return tip/3


def reference(kick: Kick):
    def rhs(t, state):
        x, v = state
        force = 2000*max(3*kick.board_m(t)-x, 0.)
        return v, force/.06-(tau*65)**2*x-12*v

    def gap(t, state):
        return state[0]-3*kick.board_m(t)

    returned = kick.release_s+kick.lift_s
    solution = solve_ivp(rhs, (0., returned+.025), (0., 0.), method='DOP853',
                         max_step=1/12000, rtol=1e-10, atol=1e-12, dense_output=True, events=gap)
    crossings = solution.t_events[0]
    require(solution.success and len(crossings)==3 and crossings[1]<returned<crossings[2],
            'Inconclusive. Unexpected contact count')
    x, v = solution.sol(.024)
    return dict(return_s=returned, contact_s=float(crossings[1]), second_s=float(crossings[2]),
                velocity_m_s=float(v), energy_j=float(.03*(v*v+(tau*65*x)**2)),
                speed_m_s=2.)


class KickMeasurement:
    def baseline(self):
        fixed = reference(Kick(False, False))
        rows = [dict(inputs=asdict(k), target=reference(k), fixed=fixed)
                for k in (Kick(*args) for args in product((False, True), repeat=2))]
        return dict(protocol=PROTOCOL, cases=rows, implementation='fixed-heel-down-released-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class KickStudyConfig:
    def get_kick_measurement_class(self): return KickMeasurement

    def get_kick_solver_class(self):
        from .luthier_kick_trial import KickSolver
        return KickSolver

    def get_kick_trial_class(self):
        from .luthier_kick_trial import KickTrial
        return KickTrial

    def configure_kick(self):
        from .luthier_kick_trial import KickSolver, KickTrial
        self.register(KickMeasurement, self.get_kick_measurement_class(), singleton=True)
        self.register(KickSolver, self.get_kick_solver_class(), singleton=True)
        self.register(KickTrial, self.get_kick_trial_class(), singleton=True)
