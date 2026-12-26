"""Observe physical motion against analytic trajectories and native events."""
from itertools import groupby, product
from math import ceil, exp, isfinite

import numpy as np
from scipy.optimize import brentq

from submediant.component_model import RATE, require
from submediant.pedal_motion import HandRecovery, Movement, PedalMotion
from submediant.percussion_events import CymbalStrike, HatPosition, HatState, event_order
from submediant.percussion_models import RockHiHatDefinition, cymbal_voice_span, selected_profile
from submediant.player_reach import StraightReach
from submediant.stick_motion import Tip, TipFlight


OBSERVATIONS = {
    "press_plates": ("cases", "time_error_ms", "si_error", "silent", "release_gain_j",
                     "dead_zone", "fixed_mj", "native_frames"),
    "sense_pressure": ("raw", "same_raw", "filtered", "directions", "error_ms", "spread_ms"),
    "time_hat": ("cases", "early_chokes", "wrong_hits", "wrong_order", "isolated", "misses"),
    "repeat_bouts": ("rows", "fresh_misses", "error", "late_error", "consistent", "recovered"),
}


def _decay(speed, grip, duration):
    energy = .02*speed**2
    fraction = .25+.5*speed

    def reservoirs(t):
        exposure = max(0., (grip-.2)/.8)*min(t, duration)
        return (energy*fraction*exp(-12*t-96*exposure),
                energy*(1-fraction)*exp(-8*t-32*exposure))

    loss = brentq(lambda t: sum(reservoirs(t))-.1*energy, 0., 1.)
    return *reservoirs(.06), loss


def _voices(frame, close, lift):
    a, b = (RockHiHatDefinition(k, k) for k in ("primary", "secondary"))
    ring = CymbalStrike("ring", 120, a.id, .6)
    test = CymbalStrike("test", frame, a.id, .6)
    twin = CymbalStrike("twin", frame, b.id, .6)
    events = (ring, test, twin, HatPosition("open", 0, a.id, HatState.OPEN),
              HatPosition("independent", 0, b.id, HatState.OPEN),
              HatPosition("close", close, a.id, HatState.CLOSED),
              HatPosition("lift", lift, a.id, HatState.OPEN))

    def read(hat, strike):
        span = cymbal_voice_span(hat, strike, events)
        return (selected_profile(hat, strike, events) is hat.profile.opened,
                span.choke_frame, span.frames)

    order = tuple(e.id for e in sorted(events, key=event_order) if e.id in ("test", "close", "lift"))
    return read(a, ring), read(a, test), read(b, twin), order


class PedalActions:
    def __init__(self, pedal: PedalMotion, recovery: HandRecovery, flight: TipFlight,
                 reach: StraightReach):
        self.pedal, self.recovery, self.flight, self.reach = pedal, recovery, flight, reach

    def press_plates(self, rate: int):
        errors, times, gains = [], [], []
        dead = True
        for speed in (.25, .75):
            samples = {}
            for grip, hold in product((0., .1, .6, 1.), (5, 60)):
                wash, ping, loss = _decay(speed, grip, hold/1000)
                r = self.pedal.close(rate, speed, grip, hold*rate//1000, rate*60//1000)
                times.extend((abs(1000*r.contact_frame/rate-4/speed),
                              abs(1000*r.loss_frame/rate-1000*loss)))
                errors.extend((abs(r.impulse_ns-.04*speed), abs(r.wash_j-wash),
                               abs(r.ping_j-ping), abs(r.wash_j+r.ping_j-wash-ping),
                               abs(r.gap_m-min(.004, (.06-hold/1000)*speed))))
                samples[grip, hold] = r
            dead &= all(samples[0., h] == samples[.1, h] for h in (5, 60))
            short, long = samples[1., 5], samples[1., 60]
            gains.append(short.wash_j+short.ping_j-long.wash_j-long.ping_j)
        quiet = self.pedal.close(rate, .75, 1., rate//200, rate*60//1000, silent=True)
        times.append(abs(1000*quiet.contact_frame/rate-4/.75))
        errors.append(abs(quiet.gap_m-.004))
        hat = RockHiHatDefinition("hat", "Hat")
        events = (HatPosition("open", 0, hat.id, HatState.OPEN),
                  CymbalStrike("ring", 1, hat.id, .6),
                  HatPosition("shut", 2400, hat.id, HatState.CLOSED),
                  HatPosition("lift", 2520, hat.id, HatState.OPEN))
        require(all(map(isfinite, errors+times)), "Nonfinite pedal measurement")
        return dict(cases=(len(times)+1)//2, time_error_ms=max(times), si_error=max(errors),
                    silent=quiet.impulse_ns == quiet.wash_j == quiet.ping_j == 0 and quiet.loss_frame is None,
                    dead_zone=dead, release_gain_j=min(gains),
                    fixed_mj=round(10*.75**2*(exp(-.72)+exp(-.48)), 3),
                    native_frames=cymbal_voice_span(hat, events[1], events).frames)

    def sense_pressure(self, jitter: float):
        raw, counts, times, directions = [], [], [], []
        for rate in (24000, 48000):
            t = np.arange(rate*2//5)/rate
            ramp = np.clip(1-abs(5*t-1)+jitter*np.sin(400*np.pi*t), 0., 1.)
            raw.append(int(np.count_nonzero(np.diff(ramp >= .5))))
            switches = list(self.pedal.transitions(rate, ramp))
            counts.append(len(switches))
            directions.append([state for _, state in switches] == [True, False])
            times.append([1000*i/rate for i, _ in switches])
        counts_only = dict(raw=raw[0], same_raw=raw[0] == raw[1], filtered=max(counts),
                           directions=all(directions))
        if not all(directions):
            return counts_only
        return dict(**counts_only,
                    error_ms=max(abs(t-ref) for pair in times for t, ref in
                                 zip(pair, (115.792, 314.042), strict=True)),
                    spread_ms=max(abs(a-b) for a, b in zip(*times, strict=True)))

    def time_hat(self, speed: float):
        early = wrong = order = misses = cases = 0
        isolated = True
        free = (True, None, 76800)
        for duration in (120, 1440):
            close = 600+round(.004*RATE/speed)
            lift = close+duration
            contact = 600+self.pedal.close(RATE, speed, 1., duration, 0, silent=True).contact_frame
            for edge, offset in product((close, lift), (-1, 0, 1)):
                frame = edge+offset
                if frame < close:
                    hit, ids = (True, close, close-frame+120), ("test", "close", "lift")
                elif frame < lift:
                    hit, ids = (False, None, 31200), ("close", "test", "lift")
                else:
                    hit, ids = free, ("close", "lift", "test")
                target = ((True, close, close), hit, free, ids)
                baseline = _voices(frame, 600, 600+duration)
                early += baseline[0] != target[0]
                wrong += baseline[1] != hit
                order += baseline[3] != ids
                isolated &= baseline[2] == free
                misses += _voices(frame, contact, contact+duration) != target
                cases += 1
        return dict(cases=cases, early_chokes=early, wrong_hits=wrong, wrong_order=order,
                    isolated=isolated, misses=misses)

    def repeat_bouts(self, period_ms: int, mirrored: bool):
        period = period_ms*RATE//1000
        tip = Tip(.04, .6, 24., 0.)
        fresh = self.flight.solve(tip, 2.)
        consistent = True
        rows = missed = late_error = 0
        error = 0.
        impulses = {0: [], 1: []}
        for rest in (0, 240, 960):
            moves = [Movement(str(hand), i*period+hand*period//2+(rest*RATE//1000 if i >= 6 else 0),
                              240 if bool(hand) == mirrored else 180)
                     for i in range(12) for hand in (0, 1)]

            def run(block):
                groups = (group for _, group in groupby(moves, lambda m: m.frame//block))
                return tuple(self.recovery.plan(groups, RATE, period, 480, 3000, 2.))

            budgets = run(127)
            consistent &= budgets == run(512)
            for i, (move, budget) in enumerate(zip(moves, budgets, strict=True)):
                rows += 1
                load = sum(m.distance_mm/2000*exp(-(move.frame-m.frame)/(.4*RATE))
                           for m in moves[:i] if m.hand == move.hand)
                d = move.distance_mm
                speed = 2/(1+load)
                reach = 3000*(period-480)/(RATE*(1+load))
                late = max(0, 480+ceil(d*RATE*(1+load)/3000)-period)
                apex, impulse = (.6*speed)**2/48, .064*speed
                duration = self.reach.duration((d, 0, 0), RATE, 3000, 480)
                require(isfinite(fresh.apex_m) and isfinite(fresh.first_ns), "Invalid fresh rebound")
                missed += (max(0, duration-period) != late or
                           max(abs(3000*(period-480)/RATE-reach), abs(fresh.apex_m-apex),
                               abs(fresh.first_ns-impulse)) > 1e-8)
                hit = self.flight.solve(tip, budget.strike_m_s)
                require(all(map(isfinite, (budget.range_mm, budget.late_frames, budget.strike_m_s,
                                           hit.apex_m, hit.first_ns))), "Invalid recovered stroke")
                error = max(error, abs(budget.range_mm-reach), abs(hit.apex_m-apex),
                            abs(hit.first_ns-impulse))
                late_error = max(late_error, abs(late-budget.late_frames))
                if i//2 == 6:
                    impulses[i%2].append(hit.first_ns)
        return dict(rows=rows, fresh_misses=missed, error=error, late_error=late_error,
                    consistent=consistent, recovered=all(a < b < c for a, b, c in impulses.values()))
