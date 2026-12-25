"""MOVE10. Reference pressure controls, gain-only control and exact decay energy."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import exp
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from .component_model import RATE
from .percussion_events import CymbalStrike, HatPosition, HatState
from .percussion_models import RockHiHatDefinition, cymbal_voice_span


@dataclass(frozen=True)
class Closure:
    speed_m_s: float
    grip: float
    hold_ms: int
    silent: bool = False


PROTOCOL = dict(id='MOVE10-v1', gap_m=.004, mass_kg=.04, rates=[RATE, 2*RATE],
                hold_rates_s=[12, 8], added_rates_s=[96, 32], dead_zone=.2,
                initial_wash_fraction='0.25 + 0.5*speed_m_s', retained_fraction=.1,
                jitter_hz=200, jitter_amplitude=.06, smoothing_ms=5,
                thresholds=[.45, .55], max_time_error_ms=.05, max_absolute_error=1e-9,
                hypothesis='Separate closing speed and hold effects agree with exact energy decay. '
                'Hysteresis suppresses chatter without losing reopening.',
                rule='Every case and both rates pass. Earlier release at full grip retains more '
                'energy at 60 ms. No silent impacts. One switch per ramp leg versus repeated '
                'switches in the control. Transition times agree across rates within 0.1 ms.',
                source='Local synthetic motion and exponential energy balance. Native Rock hat span.')


def exact(c, gain_only=False):
    """Closed-form residual of two populations. Time zero is first contact."""
    if c.silent:
        return dict(impulse_ns=0., wash_j=0., ping_j=0., residual_j=0., e90_ms=None)
    energy = .02*c.speed_m_s**2
    fraction = .5 if gain_only else .25+.5*c.speed_m_s
    load = 0 if gain_only else max(0., (c.grip-.2)/.8)
    def parts(t):
        exposure = load*min(t, c.hold_ms*.001)
        return (energy*fraction*exp(-12*t-96*exposure),
                energy*(1-fraction)*exp(-8*t-32*exposure))
    wash, ping = parts(.06)
    e90 = brentq(lambda t: sum(parts(t))-.1*energy, 0., 1.)
    return dict(impulse_ns=.04*c.speed_m_s, wash_j=wash, ping_j=ping,
                residual_j=wash+ping, e90_ms=e90*1000)


def ramp(rate):
    t = np.arange(rate*2//5)/rate
    return np.clip(1-abs(5*t-1)+.06*np.sin(400*np.pi*t), 0., 1.)


class PedalMeasurement:
    def baseline(self):
        hat = RockHiHatDefinition('hi-hat', 'Hi-hat')
        events = (HatPosition('open', 0, hat.id, HatState.OPEN),
                  CymbalStrike('ring', 1, hat.id, .6),
                  HatPosition('shut', RATE//10, hat.id, HatState.CLOSED),
                  HatPosition('release', RATE//10+RATE//200, hat.id, HatState.OPEN))
        span = cymbal_voice_span(hat, events[1], events)
        motions = [Closure(*x) for x in product((.25, .75), (0., .1, .6, 1.), (5, 60))]
        motions.append(Closure(.75, 1., 5, True))
        cases = [dict(motion=asdict(c), gain_only=exact(c, True), target=exact(c),
                      contact_ms=4/c.speed_m_s, gap_at_60_m=max(0., min(.004,
                      (.060-c.hold_ms*.001)*c.speed_m_s))) for c in motions]
        ramps = [dict(rate=rate, switches=int(np.count_nonzero(np.diff(ramp(rate) >= .5))))
                 for rate in PROTOCOL['rates']]
        return dict(protocol=PROTOCOL, cases=cases, ramps=ramps, native_span=asdict(span),
                    native_choke_frames=hat.choke_frames, measurement_sha256=sha256(
                        Path(__file__).read_bytes()).hexdigest())


class PedalStudyConfig:
    def get_pedal_measurement_class(self): return PedalMeasurement

    def get_pedal_motion_class(self):
        from .luthier_pedal_trial import PedalMotion
        return PedalMotion

    def get_pedal_trial_class(self):
        from .luthier_pedal_trial import PedalTrial
        return PedalTrial

    def configure_pedal(self):
        from .luthier_pedal_trial import PedalMotion, PedalTrial
        self.register(PedalMeasurement, self.get_pedal_measurement_class(), singleton=True)
        self.register(PedalMotion, self.get_pedal_motion_class(), singleton=True)
        self.register(PedalTrial, self.get_pedal_trial_class(), singleton=True)
