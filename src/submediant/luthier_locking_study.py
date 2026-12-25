"""P63a/P64a. Preserve WIND02 register labels and freeze first-return targets."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import exp, prod, sin, tau
from pathlib import Path

import numpy as np

from .luthier_onset_study import HZ
from .luthier_onset_trial import RegisterDetector
from .luthier_vent_study import Vent


PROTOCOL = dict(
    id='P64-v1', rate=24000, speed_m_s=344., command_hz=HZ, amplitudes_pa=[.25, .75],
    bell=[-.8, -.4], echo_frames=8, launch_pa=1., tolerance_pa=1e-10,
    hypothesis='Bell perturbations reject breath-scaled sine controls that pass register '
               'detection. Swapping player and bore preserves causal two-way transmission.',
    reference='Local pressure junction product and analytical player impulse response.',
    rule='P63a. Reject every intended sine label as pressure evidence. Each lip pair '
         'must distinguish length and lip frequency. P64a. Improve all serial controls, '
         'matching exact arrival and first eight incident and re-emitted differences '
         'within tolerance on every combination. Separate both reed gains and tapers.')


@dataclass(frozen=True)
class Line:
    section_frames: int
    taper: float

    def areas(self):
        return Vent(0., self.taper, 0., False).areas().tolist()

    def length_m(self):
        return 5*self.section_frames*PROTOCOL['speed_m_s']/PROTOCOL['rate']


@dataclass(frozen=True)
class Player:
    gain: float
    lip_hz: float


PLAYERS = (Player(.25, 0.), Player(.55, 0.), Player(.45, 160.), Player(.45, 240.))


def reference(line, player):
    areas = line.areas()
    transmission = prod(4*a*b/(a+b)**2 for a,b in zip(areas, areas[1:]))
    low, high = PROTOCOL['bell']
    incident = (high-low)*transmission*PROTOCOL['launch_pa']
    count = PROTOCOL['echo_frames']
    response = [incident*player.gain]+[0.]*(count-1)
    if player.lip_hz:
        omega = tau*player.lip_hz/PROTOCOL['rate']
        response = [incident*player.gain*exp(-.12*omega*n)*sin((n+1)*omega)/
                    sin(omega) for n in range(count)]
    return dict(frame=round(2*line.length_m()/PROTOCOL['speed_m_s']*PROTOCOL['rate']),
                incoming=[incident]+[0.]*(count-1), outgoing=response)


class LockingMeasurement:
    def __init__(self, detector: RegisterDetector):
        self.detector = detector

    def baseline(self):
        rate = PROTOCOL['rate']
        hz = PROTOCOL['command_hz']
        t = np.arange(rate//25)/rate
        controls = []
        for amplitude in PROTOCOL['amplitudes_pa']:
            x = amplitude*np.sin(tau*hz*t)
            label = self.detector.classify(x, round(rate/hz))
            controls.append(dict(amplitude_pa=amplitude, label=label,
                                 rms_pa=float(np.sqrt(np.mean(x*x))),
                                 pressure_claim=label=='intended'))
        cases = []
        for delay, taper, player in product((6, 8), (0., .5), PLAYERS):
            line = Line(delay, taper)
            target = reference(line, player)
            cases.append(dict(line=asdict(line), length_m=line.length_m(),
                              player=asdict(player), target=target,
                              serial_error=max(map(abs, target['outgoing']))))
        return dict(protocol=PROTOCOL, controls=controls, cases=cases,
                    detector=type(self.detector).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class LockingStudyConfig:
    def get_locking_measurement_class(self): return LockingMeasurement

    def get_locking_player_class(self):
        from .luthier_locking_trial import PressurePlayer
        return PressurePlayer

    def get_locking_bore_class(self):
        from .luthier_locking_trial import PressureLine
        return PressureLine

    def get_locking_trial_class(self):
        from .luthier_locking_trial import LockingTrial
        return LockingTrial

    def configure_locking(self):
        from .luthier_locking_trial import LockingTrial, PressureLine, PressurePlayer
        self.register(LockingMeasurement, self.get_locking_measurement_class(), singleton=True)
        self.register(PressurePlayer, self.get_locking_player_class(), singleton=True)
        self.register(PressureLine, self.get_locking_bore_class(), singleton=True)
        self.register(LockingTrial, self.get_locking_trial_class(), singleton=True)
