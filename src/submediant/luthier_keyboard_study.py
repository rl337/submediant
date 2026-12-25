"""MOVE20/21 and XK06. Freeze native keyboard gates and analytic motion targets."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import exp
from pathlib import Path

from .component_model import RATE, require
from .instrument_playback import CandidatePlaybackOptions
from .performance_model import Note
from .piano_action import PedalStruckStringKeyboard, PianoPedal
from .piano_equipment import load_piano_profile
from .struck_string_keyboard import validate_keyboard_notes

PROTOCOL = dict(
    id='MOVE20-v1', rate_hz=RATE, key_depth_mm=10, release_frame=1200,
    reset_mm=3, span_mm=190, pitch_mm=23.5, hammer_speed_m_s=2.,
    pedal_threshold=.5, stop_frame=2400, key_energy_j=.001, board_energy_j=.0001,
    transfer_per_s=4., pad_loss_per_s=80., board_loss_per_s=12.,
    hypothesis='Travel and resource occupancy predict more hand conflicts and pedal '
               'timings than binary gates. Moving the capture frame changes damper '
               'work and retained key and board energy at adjacent releases.',
    rule='Exact discrete matches. Hammer speed within 1e-9 m/s. Every energy and '
         'pad work within 1e-10 J. Reduce hand feasibility errors, pedal timing '
         'mismatches, and summed absolute energy errors on keys and board separately.')


@dataclass(frozen=True)
class Hand:
    pressed: bool
    white_steps: int
    transfer: int
    gap: int


@dataclass(frozen=True)
class Feet:
    capture_offset: int
    full_travel: int
    depth: float
    soft_release: int

    def commands(self):
        return (PianoPedal(540+self.capture_offset,'una-corda',True), PianoPedal(self.soft_release,'una-corda',False),
                PianoPedal(1140+self.capture_offset,'sostenuto',True), PianoPedal(1920,'sostenuto',False),
                PianoPedal(1440,'sustain',True), PianoPedal(1920,'sustain',False))


def gates():
    return tuple(Note(f'n{i}',600,end-600,key,.5,f'key-{key}')
                 for i,(key,end) in enumerate(((60,1200),(61,1201),(96,1202))))


def exact_energy(intervals):
    """Closed-form energy flow over constant-contact segments, starting at release."""
    keys, work = [], []
    board = .0001*exp(-12*1200/RATE)
    for opened in intervals:
        energy, lost = .001, 0.
        cuts = sorted({1200,2400} | {x for pair in opened for x in pair if 1200<x<2400})
        for a,b in zip(cuts,cuts[1:]):
            pad = 0 if any(left<=a<right for left,right in opened) else 80
            duration, rate = (b-a)/RATE, 4+pad
            decay = exp(-rate*duration)
            fed = 4*energy*(decay-exp(-12*duration))/(12-rate)
            board += fed*exp(-12*(2400-b)/RATE)
            lost += energy*(1-decay)*pad/rate
            energy *= decay
        keys.append(energy)
        work.append(lost)
    return dict(keys_j=keys, board_j=board, pad_work_j=work)


def reference(case):
    # Travel to half stroke takes 60 frames on both left-foot pedals.
    capture = 1200+case.capture_offset
    held = [key for key,end in ((60,1200),(61,1201)) if capture<=end]
    sustain = [] if case.depth<.5 else [
        [1440+case.full_travel//2, 1920+round((case.depth-.5)*case.full_travel)]]
    opened = [[(600,1980 if key in held else end), *sustain]
              for key,end in ((60,1200),(61,1201))]
    opened.append([(0,2400)])
    return dict(captured=held, sustain=sustain, soft_at_strike=case.capture_offset<=0,
                left_conflict=case.soft_release+120>capture-60, **exact_energy(opened))


class KeyboardMeasurement:
    def baseline(self):
        profile = load_piano_profile()
        require(profile.mechanics.undamped_from_pitch==91,'Changed treble damping boundary')
        hand, pedals = [], []
        for args in product((False,True),(8,9),(1119,1120,1121),(359,360,480)):
            case = Hand(*args)
            # C4 to D5 or E5. The thumb changes to finger 2 at frame 1120.
            high = 74 if case.white_steps==8 else 76
            notes = (Note('first',0,1200,60,.5,'key-60'), Note('anchor',0,1200,high,.5,f'key-{high}'),
                     Note('again',1200+case.gap,600,60,.5,'key-60'))
            validate_keyboard_notes(notes,21,108,4096)
            expected = dict(bottom=1080 if case.pressed else 600, hammer_m_s=2.,
                            reset=1560, span_ok=case.white_steps==8, continuous=case.transfer<=1120,
                            repeat=case.gap>=360)
            hand.append(dict(inputs=asdict(case), before_feasible=True, reference=expected))
        notes = gates()
        for args in product((-1,0,1),(240,480),(.25,.75,1.),(960,1200)):
            case = Feet(*args)
            action = PedalStruckStringKeyboard(profile,CandidatePlaybackOptions(),case.commands())
            intervals = action._pedal_intervals(2400)
            available = action._availability(notes,intervals,2400)
            opened = [available[n.pitch] for n in notes]
            before = dict(captured=[n.pitch for n in notes[:2] if n.start_frame<1140+case.capture_offset<=n.end_frame],
                          sustain=[list(pair) for pair in intervals['sustain']],
                          soft_at_strike=any(a<=600<b for a,b in intervals['una-corda']),
                          left_conflict=False, **exact_energy(opened))
            pedals.append(dict(inputs=asdict(case), before=before, reference=reference(case)))
        return dict(protocol=PROTOCOL, hand=hand, pedals=pedals,
                    implementation=PedalStruckStringKeyboard.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class KeyboardStudyConfig:
    def get_keyboard_measurement_class(self): return KeyboardMeasurement

    def get_keyboard_motion_class(self):
        from .luthier_keyboard_trial import KeyboardMotion
        return KeyboardMotion

    def get_keyboard_trial_class(self):
        from .luthier_keyboard_trial import KeyboardTrial
        return KeyboardTrial

    def configure_keyboard(self):
        from .luthier_keyboard_trial import KeyboardMotion, KeyboardTrial
        self.register(KeyboardMeasurement,self.get_keyboard_measurement_class(),singleton=True)
        self.register(KeyboardMotion,self.get_keyboard_motion_class(),singleton=True)
        self.register(KeyboardTrial,self.get_keyboard_trial_class(),singleton=True)
