"""HIT01. Frozen contact against a wire at a displacement zero crossing."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from . import luthier_contact, piano_hammer
from .component_model import RATE, number, require
from .luthier_contact import ContactResolution, HammerContact
from .piano_hammer import PianoHammer


@dataclass(frozen=True)
class WireCrossing:
    """Residual fundamental at the contact point, positive along the strike."""
    hz: float
    speed_m_s: float

    def __post_init__(self):
        number(self.hz, 27.5, 4186., 'Wire frequency')
        number(self.speed_m_s, -1., 1., 'Wire speed')


PROTOCOL = dict(
    id='L2-HIT01-v1', base='3093a7b', observation_hz=RATE,
    hypothesis='Including free wire motion halves second impulse error at both zero crossings.',
    frequencies_hz=[110., 220., 440.], wire_speeds_m_s=[-.4, .4],
    hammer_velocity=.6, shifted=False, end_s=(4*RATE//70)/(4*RATE),
    reference='DOP853, hammer mass, free fundamental, reflection-free incremental impedance',
    reference_tolerance_ns=1e-8, max_error_ratio=.5, max_relative_error=.02,
    control='At rest preserve H01 midpoint force bins exactly',
)


def impulse(force):
    """Integrate mean sample-bin forces in newtons, including zero padding."""
    samples = np.asarray(force, dtype=float)
    require(samples.ndim == 1 and samples.size > 0 and np.isfinite(samples).all()
            and np.min(samples) >= 0 and samples.sum() > 0, 'Invalid contact trace')
    return float(samples.sum()/RATE)


class CrossingReference:
    """Integrate absolute positions and momentum independently of the contact stepper."""

    def solve(self, hammer: PianoHammer, wire: WireCrossing, tolerance):
        mass, stiffness = hammer.effective_parameters(wire.hz)
        z = hammer.tension_n / (2 * hammer.speaking_length(wire.hz) * wire.hz)
        omega = 2*np.pi*wire.hz
        initial_speed = .25 + 3.7*PROTOCOL['hammer_velocity']

        def derivative(_, state):
            x, v, free, speed, driven = state
            force = stiffness * max(x-free-driven, 0.)**hammer.felt_exponent
            return v, -force/mass, speed, -omega**2*free, force/(2*z)

        def separated(_, state):
            return state[0]-state[2]-state[4]

        separated.direction = -1
        separated.terminal = True
        answer = solve_ivp(derivative, (0., PROTOCOL['end_s']),
                           [0., initial_speed, 0., wire.speed_m_s, 0.],
                           method='DOP853', events=separated, max_step=1/(32*wire.hz),
                           rtol=tolerance, atol=tolerance*1e-4)
        require(answer.success, 'Inconclusive. Wire reference integration failed')
        return float(mass*(initial_speed-answer.y[1, -1]))


class RestrikeMeasurement:
    def __init__(self, contact: HammerContact, reference: CrossingReference):
        self.contact = contact
        self.reference = reference

    def baseline(self):
        require(self.contact.resolution == ContactResolution(), 'Expected H01 resolution')
        hammer = PianoHammer()
        rows = []
        for hz in PROTOCOL['frequencies_hz']:
            fresh = self.contact.force(hammer, hz, PROTOCOL['hammer_velocity'])
            for speed in PROTOCOL['wire_speeds_m_s']:
                wire = WireCrossing(hz, speed)
                target = self.reference.solve(hammer, wire, 1e-11)
                change = abs(target-self.reference.solve(hammer, wire, 1e-9))
                require(target > 0 and change <= PROTOCOL['reference_tolerance_ns'],
                        'Inconclusive. Wire reference convergence failed')
                rows.append(dict(wire=asdict(wire), target_ns=target, convergence_ns=change,
                                 fresh_ns=impulse(fresh), error_ns=abs(impulse(fresh)-target),
                                 fresh_sha256=sha256(fresh.astype('<f8').tobytes()).hexdigest()))
        return dict(protocol=PROTOCOL, cases=rows, hammer=asdict(hammer) | {'registers': []},
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    contact=self.contact.implementation_id,
                    reference=type(self.reference).__qualname__,
                    source_sha256={m.__name__: sha256(Path(m.__file__).read_bytes()).hexdigest()
                                   for m in (piano_hammer, luthier_contact)})
