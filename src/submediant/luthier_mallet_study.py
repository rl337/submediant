"""HIT02. Frozen exponential pulse and independent adaptive contact target."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from . import struck_bar_response
from .component_model import RATE, number, require
from .xylophone_compiler import BEAM_ROOTS
from .xylophone_runtime import shape_weight


PROTOCOL = dict(
    id='HIT02-v1', hypothesis='Moving contact improves upper-mode suppression predictions.',
    reference='Local synthetic DOP853 four-mode collision through first separation',
    modal_mass_kg=.05, mallet_kg=.024, fundamental_hz=440., beam_roots=list(BEAM_ROOTS),
    stiffness_n_m15=[5e5, 6e6], positions=[.32, .44], speeds_m_s=[.6, 1.2, 2.4],
    fit_position=.37, fit_speed_m_s=1.4, pulse_hz=RATE, fit_grid=[1e-5, 1e-3, 201],
    reference_max_steps_s=[2e-5, 1e-5], max_change_db=1e-5, max_change_fraction=1e-6,
    min_shape_squared=.01, candidate_hz=1536000, max_duration_error=.05,
    max_error_factor=.75, rule='All held-out cases must pass both gates.')


@dataclass(frozen=True)
class MalletImpact:
    stiffness_n_m15: float
    speed_m_s: float
    position: float

    def __post_init__(self):
        number(self.position, 0., 1., 'Strike fraction')
        number(self.stiffness_n_m15, 1e5, 1e7, 'Tip stiffness')
        number(self.speed_m_s, .1, 3., 'Strike speed')
        require(self.participation[0] >= PROTOCOL['min_shape_squared'], 'Fundamental node')

    @property
    def participation(self):
        return np.array([shape_weight(root, self.position) for root in BEAM_ROOTS])

    @property
    def omega(self):
        return 2*np.pi*PROTOCOL['fundamental_hz']*(np.array(BEAM_ROOTS)/BEAM_ROOTS[0])**2


def ratio_db(energies):
    require(np.isfinite(energies).all() and min(energies) >= 0
            and energies[0] > 0 and sum(energies[1:]) > 0, 'Undefined modal energy ratio')
    return float(10*np.log10(sum(energies[1:])/energies[0]))


def reference(hit, step):
    """Integrate absolute mallet position and unit modal coordinates in SI."""
    p = PROTOCOL
    shape = np.sqrt(hit.participation)
    omega2 = hit.omega**2

    def compression(t, state):
        return state[0] - shape @ state[1:5]

    compression.terminal = True
    compression.direction = -1

    def rhs(t, state):
        force = hit.stiffness_n_m15*max(compression(t, state), 0.)**1.5
        acc = shape*(force/p['modal_mass_kg']) - omega2*state[1:5]
        return np.r_[state[5:], -force/p['mallet_kg'], acc]

    initial = np.zeros(10)
    initial[5] = hit.speed_m_s
    sol = solve_ivp(rhs, (0., .01), initial, events=compression, method='DOP853',
                    rtol=1e-10, atol=1e-13, max_step=step)
    require(sol.status == 1 and sol.t[-1] > 0., 'Inconclusive. No separation')
    state = sol.y[:, -1]
    energy = .5*p['modal_mass_kg']*(state[6:]**2 + omega2*state[1:5]**2)
    residual = abs((energy.sum()+.5*p['mallet_kg']*state[5]**2)/(.5*p['mallet_kg']*hit.speed_m_s**2)-1)
    require(residual <= p['max_change_fraction'], 'Inconclusive. Reference energy drift')
    return ratio_db(energy), float(sol.t[-1]), float(residual)


def target(hit):
    a, b = [reference(hit, step) for step in PROTOCOL['reference_max_steps_s']]
    change = abs(a[0]-b[0])
    duration_change = abs(a[1]/b[1]-1)
    require(change <= PROTOCOL['max_change_db'] and duration_change <= PROTOCOL['max_change_fraction'],
            'Inconclusive. Mallet reference failed to converge')
    return dict(upper_db=b[0], duration_s=b[1], energy_drift=b[2],
                grid_change_db=change, duration_change_fraction=duration_change)


def pulse(hit, tau):
    # Each bin is a discrete impulse. Modal energy scales with the squared
    # force transform and squared mode shape divided by twice the common mass.
    values = struck_bar_response.contact_pulse(float(tau))
    transform = np.exp(-1j*np.outer(hit.omega, np.arange(len(values))/RATE)) @ values
    return dict(upper_db=ratio_db(hit.participation*abs(transform)**2),
                support_s=len(values)/RATE, tau_s=float(tau))


class MalletMeasurement:
    def baseline(self):
        p = PROTOCOL
        fits, cases = [], []
        for stiffness in p['stiffness_n_m15']:
            train = MalletImpact(stiffness, p['fit_speed_m_s'], p['fit_position'])
            ref = target(train)
            options = (pulse(train, tau) for tau in np.geomspace(*p['fit_grid']))
            best = min(options, key=lambda row: abs(row['upper_db']-ref['upper_db']))
            fits.append(dict(hit=asdict(train), target=ref, pulse=best))
            for position in p['positions']:
                for speed in p['speeds_m_s']:
                    hit = MalletImpact(stiffness, speed, position)
                    ref = target(hit)
                    before = pulse(hit, best['tau_s'])
                    cases.append(dict(hit=asdict(hit), target=ref, pulse=before,
                                      error_db=abs(before['upper_db']-ref['upper_db'])))
        return dict(protocol=p, fits=fits, cases=cases,
                    comparator='submediant.struck_bar_response.contact_pulse',
                    comparator_sha256=sha256(Path(struck_bar_response.__file__).read_bytes()).hexdigest(),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class MalletStudyConfig:
    def get_mallet_measurement_class(self):
        return MalletMeasurement

    def get_moving_mallet_class(self):
        from .luthier_mallet_trial import MovingMallet
        return MovingMallet

    def get_mallet_trial_class(self):
        from .luthier_mallet_trial import MalletTrial
        return MalletTrial

    def configure_mallet(self):
        from .luthier_mallet_trial import MalletTrial, MovingMallet
        self.register(MalletMeasurement, self.get_mallet_measurement_class(), singleton=True)
        self.register(MovingMallet, self.get_moving_mallet_class(), singleton=True)
        self.register(MalletTrial, self.get_mallet_trial_class(), singleton=True)
