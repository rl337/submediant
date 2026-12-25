"""HIT08. Two freely moving effective edges, independently reduced to relative motion."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from scipy.integrate import solve_ivp

from .component_model import require
from .luthier_pedal_study import PROTOCOL as FOOT
from .percussion_models import HiHatAssembly


@dataclass(frozen=True)
class RimPair:
    top_speed: float
    bottom_speed: float
    gap_m: float = FOOT['gap_m']
    top_kg: float = FOOT['mass_kg']
    bottom_kg: float = .06
    stiffness: float = 8e6


PROTOCOL = dict(id='HIT08-v1', rate=96000, duration_s=.03, reference_steps_s=[.00002, .00001],
                max_refinement=1e-6, max_impulse_fraction=.05, max_time_s=.001,
                hypothesis='Two moving rims predict pedal-only impulse and first contact.',
                rule='All contacts within time and impulse bounds. Positive gap gives zero force. '
                'All trajectories conserve total momentum within 1e-12 N s.',
                source='Synthetic elastic Hertz point contact with an adaptive relative-coordinate target.')


def reference(pair, step):
    relative = pair.top_speed-pair.bottom_speed
    first = pair.gap_m/relative if relative > 0 else float('inf')
    if first >= PROTOCOL['duration_s']:
        return dict(first_s=None, impulse_ns=0., duration_s=None)
    mass = 1/(1/pair.top_kg+1/pair.bottom_kg)

    def rhs(t, state):
        force = pair.stiffness*max(0., state[0])**1.5
        return state[1], -force/mass, force

    def opened(t, state): return state[0]
    opened.direction = -1
    opened.terminal = True
    sol = solve_ivp(rhs, (first, PROTOCOL['duration_s']), (0., relative, 0.), method='DOP853',
                    max_step=step, events=opened, rtol=1e-11, atol=1e-14)
    require(sol.status == 1, 'Inconclusive. No separation')
    impulse = float(sol.y[2, -1])
    require(abs(impulse/(2*mass*relative)-1) < 1e-6, 'Elastic impact mismatch')
    return dict(first_s=first, impulse_ns=impulse, duration_s=float(sol.t[-1]-first))


class HatsMeasurement:
    def baseline(self):
        rows = []
        for v, w in [(.25, 0), (.5, 0), (.75, 0), (.5, .15), (.5, -.15), (.1, 0), (.25, .4)]:
            pair = RimPair(v, w)
            coarse, fine = [reference(pair, dt) for dt in PROTOCOL['reference_steps_s']]
            change = max(abs(coarse[k]/a-1) for k, a in fine.items() if a) if fine['impulse_ns'] else 0.
            require(change <= PROTOCOL['max_refinement'], 'Unresolved relative contact')
            rows.append(dict(pair=asdict(pair), target=fine, refinement=change))
        return dict(protocol=PROTOCOL, assembly=asdict(HiHatAssembly()), cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class HatsStudyConfig:
    def get_hats_measurement_class(self): return HatsMeasurement

    def get_moving_rims_class(self):
        from .luthier_hats_trial import MovingRims
        return MovingRims

    def get_hats_trial_class(self):
        from .luthier_hats_trial import HatsTrial
        return HatsTrial

    def configure_hats(self):
        from .luthier_hats_trial import MovingRims, HatsTrial
        self.register(HatsMeasurement, self.get_hats_measurement_class(), singleton=True)
        self.register(MovingRims, self.get_moving_rims_class(), singleton=True)
        self.register(HatsTrial, self.get_hats_trial_class(), singleton=True)
