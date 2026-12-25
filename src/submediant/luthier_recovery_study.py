"""MOVE12 and MOVE26. Freeze command-time hats and memoryless reaches."""
from hashlib import sha256
from itertools import product
from math import ceil, exp
from pathlib import Path

from .component_model import RATE
from .luthier_reach_trial import StraightReach
from .luthier_rebound_study import Stroke, ballistic
from .percussion_events import CymbalStrike, HatPosition, HatState, event_order
from .percussion_models import RockHiHatDefinition, cymbal_voice_span, selected_profile

PROTOCOL = dict(
    id='MOVE12-v1', rate_hz=RATE, press=600, gap_m=.004, blocks=[127,512],
    recovery_frames=480, initial_speed_mm_s=3000, drive_m_s=2., relaxation_ms=400,
    bout_length=6, dose_per_m=.5, tolerance=1e-8,
    hypothesis='Pedal travel resolves strike state and choke timing on one hat without '
               'affecting the other. Per-hand recovery predicts range, lateness, rebound '
               'and impulse drift under fixed commands better than resetting each time.',
    rule='Reduce incorrect rows per question, match all frame and state results exactly '
         'and continuous values within 1e-8 in their units. Keep both partitions equal. '
         'Longer rests increase second-bout initial impulse in every hand and schedule.',
    scope='Synthetic movements. No measured physiology or audio claims.')


def voices(strike, close, release):
    main, other = (RockHiHatDefinition(name,name) for name in ('primary','secondary'))
    early = CymbalStrike('ring', 120, main.id, .6)
    hit = CymbalStrike('test', strike, main.id, .6)
    twin = CymbalStrike('twin', strike, other.id, .6)
    # Put strikes before controls on input to test same-frame control priority.
    events = (early,hit,twin,HatPosition('open',0,main.id,HatState.OPEN),
              HatPosition('independent',0,other.id,HatState.OPEN),
              HatPosition('close',close,main.id,HatState.CLOSED),
              HatPosition('lift',release,main.id,HatState.OPEN))
    def voice(hat, event):
        span = cymbal_voice_span(hat,event,events)
        return dict(opened=selected_profile(hat,event,events) is hat.profile.opened,
                    choke=span.choke_frame, frames=span.frames)
    order = [e.id for e in sorted(events,key=event_order) if e.id in ('test','close','lift')]
    return dict(ring=voice(main,early), hit=voice(main,hit), twin=voice(other,twin), order=order)


def hat_cases():
    for speed, hold, boundary, offset in product((.25,.75),(5,60),('close','lift'),(-1,0,1)):
        # Count 4 mm of travel analytically. Keep closure until the first opening frame.
        close = 600+round(.004*RATE/speed)
        duration = hold*RATE//1000
        lift = close+duration
        strike = (close if boundary=='close' else lift)+offset
        inputs = dict(speed_m_s=speed, hold_ms=hold, boundary=boundary, offset=offset, strike=strike)
        free = dict(opened=True,choke=None,frames=76800)
        if strike<close:
            hit = dict(opened=True,choke=close,frames=close-strike+120)
            order = ['test','close','lift']
        elif strike<lift:
            hit = dict(opened=False,choke=None,frames=31200)
            order = ['close','test','lift']
        else:
            hit = free
            order = ['close','lift','test']
        target = dict(ring=dict(opened=True,choke=close,frames=close),hit=hit,twin=free,order=order)
        yield dict(inputs=inputs, before=voices(strike,600,600+duration), target=target)


def movements(gap_ms, rest_ms, mirrored):
    for i in range(12):
        for j, hand in enumerate(('RH','LH')):
            time = i*gap_ms + j*gap_ms//2 + (rest_ms if i>=6 else 0)
            yield dict(hand=hand, frame=time*RATE//1000, index=i,
                       distance_mm=240 if bool(j)==mirrored else 180)


def expected(inputs):
    # Sum all prior pulses directly. The candidate carries a recursive state.
    for move in inputs:
        load = sum(m['distance_mm']/2000 * exp(-(move['frame']-m['frame'])/(.4*RATE))
                   for m in inputs if m['hand']==move['hand'] and m['frame']<move['frame'])
        yield move, load


class RecoveryMeasurement:
    def __init__(self, reach: StraightReach):
        self.reach = reach

    def baseline(self):
        bouts = []
        for gap, rest, mirror in product((100,140),(0,240,960),(False,True)):
            events = list(movements(gap,rest,mirror))
            rows = []
            for move, load in expected(events):
                d = move['distance_mm']
                span = gap*RATE//1000
                budget = self.reach.duration((d,0,0),RATE,3000,480)
                fresh = ballistic(Stroke(2.,0.))
                before = dict(range_mm=3000*(span-480)/RATE, late_frames=max(0,budget-span),
                              apex_m=fresh['height_m'], impulse_ns=fresh['first_ns'])
                speed = 2/(1+load)
                target = dict(range_mm=3000*(span-480)/(RATE*(1+load)),
                              late_frames=max(0,480+ceil(d*RATE*(1+load)/3000)-span),
                              apex_m=(.6*speed)**2/48, impulse_ns=.064*speed)
                rows.append(dict(move=move,before=before,target=target))
            bouts.append(dict(gap_ms=gap,rest_ms=rest,mirrored=mirror,rows=rows))
        return dict(protocol=PROTOCOL, hats=list(hat_cases()), bouts=bouts,
                    reach=self.reach.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class RecoveryStudyConfig:
    def get_recovery_measurement_class(self): return RecoveryMeasurement
    def get_recovery_solver_class(self):
        from .luthier_recovery_trial import RecoverySolver
        return RecoverySolver

    def get_recovery_trial_class(self):
        from .luthier_recovery_trial import RecoveryTrial
        return RecoveryTrial

    def configure_recovery(self):
        from .luthier_recovery_trial import RecoverySolver, RecoveryTrial
        self.register(RecoveryMeasurement,self.get_recovery_measurement_class(),singleton=True)
        self.register(RecoverySolver,self.get_recovery_solver_class(),singleton=True)
        self.register(RecoveryTrial,self.get_recovery_trial_class(),singleton=True)
