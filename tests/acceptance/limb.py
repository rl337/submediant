"""Compare prescribed player movement with fixed clocks and mechanical references."""
from itertools import product
from math import exp

import numpy as np
from scipy.linalg import expm
from scipy.special import jn_zeros

from submediant.component_model import RATE, require
from submediant.limb_motion import (
    BarSection, ContactClock, ContactDamping, GripLimits, GripMotion, SectionMotion,
)
from submediant.luthier_acoustic_models import MembraneProjection
from submediant.mallet_performance import MalletRole, MalletScore, ScoredMalletStrike
from submediant.percussion_events import DrumStrike, HatPosition, HatState
from submediant.player_reach import LimbDemand, LimbPlan, LimbPlanner

from .contact import integrate_disk


OBSERVATIONS = {
    'head_hold': ('rows', 'partials', 'control_misses', 'energy_error'),
    'reserve_contact': ('rows', 'control_misses', 'release_error', 'overlap_error', 'plan_errors'),
    'joint_contacts': ('rows', 'control_misses', 'lag_error', 'interval_error', 'plan_errors'),
    'mallet_landing': ('rows', 'control_misses', 'late', 'collisions', 'both', 'accepted',
                       'damped', 'frame_error', 'wrong', 'energy_error'),
    'section_velocity': ('traces', 'control_error', 'velocity_error', 'even_error',
                         'center_error', 'mirror_error', 'minimum_twist'),
}


def hit(name, frame, limb, duration=1):
    event = (HatPosition(name, frame, 'hi-hat', HatState.CLOSED) if name == 'hat'
             else DrumStrike(name, frame, 'kick' if limb.endswith('F') else 'snare', .7))
    return LimbDemand(event, (limb,), duration, limb)


def fixed_plan(tasks):
    # Every limb is specified. Check each earlier reservation directly.
    for i, task in enumerate(tasks):
        for prior in tasks[:i]:
            if prior.required == task.required and prior.event.frame + prior.occupied_frames > task.event.frame:
                return LimbPlan((), task.event.id)
    return LimbPlan((tuple(t.required for t in tasks),))


def compare(planner, authored, predicted, reference, blocks):
    target = fixed_plan(reference)
    old = fixed_plan(authored)
    errors = 0
    for width in blocks:
        require(planner.assign(authored, width) == old, 'Invalid trigger control')
        errors += planner.assign(predicted, width) != target
    return int(old.status != target.status), errors


class LimbActions:
    def __init__(self, planner: LimbPlanner, clock: ContactClock, damping: ContactDamping,
                 membrane: MembraneProjection, grip: GripMotion, section: SectionMotion):
        self.planner, self.clock, self.damping = planner, clock, damping
        self.membrane, self.grip, self.section = membrane, grip, section

    def head_hold(self, *, dwells: list, radii: list, loads: list):
        def projection(distance, reference):
            pairs = [integrate_disk(m, jn_zeros(m, 2), distance, 0., .05, nodes=20, angles=80)
                     if reference else self.membrane.project(distance=distance, angle_rad=0.,
                         radius=.05, angular_order=m, radial_count=2) for m in range(4)]
            return np.concatenate(pairs)[:, 0]

        drive, source = projection(.45, False), projection(.45, True)
        errors, misses = [], 0
        for radius in radii:
            touch, patch = projection(radius, False), projection(radius, True)
            for dwell, load in product(dwells, loads):
                frames = dwell-120
                target = source**2*np.exp(-2*(2+20*load*patch**2)*frames/RATE)
                before = source**2*np.exp(-4*frames/RATE)
                result = self.damping.energies(drive, touch, frames, load, 2., 20.)
                require(result.shape == target.shape, 'Missing head mode')
                misses += int(np.max(abs(before-target)) > 1e-9)
                errors.append(abs(result-target))
        return dict(rows=len(errors), partials=np.size(errors), control_misses=misses,
                    energy_error=float(np.max(errors)))

    def reserve_contact(self, *, limb: str, reservations: list, blocks: list):
        misses = errors = release = overlap = rows = 0
        for hold, recovery, distance, free, attempts in reservations:
            for frame in attempts:
                first = 'hat' if limb == 'LF' else 'touch'
                rest = (hit('strike', 120, 'RF' if limb == 'LF' else 'RH'), hit('next', frame, limb))
                initial = hit(first, 0, limb)
                reserved = self.clock.reserve(initial, hold, recovery, (distance, 0, 0), 3000)
                require(initial == hit(first, 0, limb) and
                        reserved == hit(first, 0, limb, reserved.occupied_frames), 'Changed event')
                before, wrong = compare(self.planner, (initial, *rest), (reserved, *rest),
                                        (hit(first, 0, limb, free), *rest), blocks)
                rows += 1
                misses += before
                errors += wrong
                release = max(release, abs(reserved.occupied_frames-free))
                overlap = max(overlap, abs(max(0, reserved.occupied_frames-frame)-max(0, free-frame)))
        return dict(rows=rows, control_misses=misses, release_error=release,
                    overlap_error=overlap, plan_errors=errors)

    def joint_contacts(self, *, delays: dict, repetitions: list, blocks: list):
        def phrase(hand, hat=0, kick=0, stick=0):
            return (hit('start', 0, 'RH', 1200), hit('hat', 1080+hat, 'LF', 2400),
                    hit('first', 1140+kick, 'RF', 240), hit('next', 1200+stick, hand))

        misses = errors = lag = interval = rows = 0
        for clock, lf, rf, lh, rh in repetitions:
            for hand, offset in (('LH', lh), ('RH', rh)):
                authored = phrase(hand)
                moved = tuple(self.clock.predict(t, clock, delays) for t in authored[1:])
                require(authored == phrase(hand), 'Changed authored contacts')
                expected = phrase(hand, lf, rf, offset)
                frames = [t.event.frame for t in moved]
                lag = max(lag, *(abs(f-t.event.frame) for f, t in zip(frames, expected[1:])))
                require(moved == phrase(hand, frames[0]-1080, frames[1]-1140, frames[2]-1200)[1:],
                        'Changed contact ownership or duration')
                interval = max(interval, abs(frames[1]-frames[0]-64),
                               abs(frames[2]-frames[1]-(64 if hand == 'LH' else 48)))
                before, wrong = compare(self.planner, authored, (authored[0], *moved), expected, blocks)
                misses += before
                errors += wrong
                rows += 1
        return dict(rows=rows, control_misses=misses, lag_error=lag,
                    interval_error=interval, plan_errors=errors)

    def mallet_landing(self, *, spans_mm: list, targets_mm: list, gaps_ms: list):
        limits = GripLimits(160, 16, 2400, 800, 480, 480, 80.)
        misses = late = collisions = both = accepted = damped = wrong = timing = 0
        errors = []
        t, z = np.mgrid[0:1:17j, 0:1:17j]
        for span, alt, x, ms in product(spans_mm, (False, True), targets_mm, gaps_ms):
            opening = 80 if span else 0
            first, gap = -160+opening//2, ms*RATE//1000
            strikes = tuple(ScoredMalletStrike(f'hit{i}', 'bars', frame/RATE, .01, 76+pos//40,
                                               .8, MalletRole.MELODY)
                            for i, (pos, frame) in enumerate(((first, 0), (x, gap))))
            score = MalletScore('transition', 60, 1, strikes)
            direction = -1 if alt else 1
            center = x-direction*span//2
            frames = 0
            while (abs(center+direction*160)*RATE > frames*2400 or
                   abs(span-opening)*RATE > frames*800):
                frames += 1
            if not alt:
                frames += 480
            active = (1-t)*(-direction*160)+t*center + z*direction*((1-t)*opening+t*span)/2
            other = direction*(160-z*opening/2)
            blocked = bool(np.min(direction*(other-active)) < 16)
            feasible = frames <= gap and not blocked
            damping = feasible and span and x-direction*span == first
            actual = self.grip.land(limits, opening, span, x, alt, gap)
            require(type(actual.ready_frames) is int and actual.ready_frames >= 0, "Invalid ready frame")
            misses += bool(score.strikes) != feasible
            late += actual.ready_frames > gap
            collisions += actual.collision
            both += actual.collision and actual.ready_frames > gap
            accepted += actual.accepted
            damped += actual.remaining_energy < 1.
            timing = max(timing, abs(actual.ready_frames-frames))
            wrong += (actual.collision, actual.accepted) != (blocked, feasible)
            errors.append(abs(actual.remaining_energy-(exp(-80*.02) if damping else 1.)))
        return dict(rows=len(errors), control_misses=misses, late=late, collisions=collisions,
                    both=both, accepted=accepted, damped=damped, wrong=wrong,
                    frame_error=timing, energy_error=float(np.max(errors)))

    def section_velocity(self, *, strikes_mm: list, pickups_mm: list, frames: int):
        section = BarSection(.04, .012, 440., 1310.)
        low, high = (2*np.pi*np.array([440., 1310.]))**2
        spring = np.array([[low+high, low-high], [low-high, low+high]])/2
        step = expm(np.block([[np.zeros((2, 2)), np.eye(2)], [-spring, np.zeros((2, 2))]])/RATE)
        bend = .025*np.cos(2*np.pi*440*np.arange(frames)/RATE)
        traces, control, errors = {}, [], []
        for strike in strikes_mm:
            state = np.r_[0., 0., np.array([12-strike, 12+strike])/24*.001/.02]
            rails = []
            for _ in range(frames):
                rails.append(state[2:])
                state = step@state
            for pickup in pickups_mm:
                target = np.array(rails) @ (np.array([12-pickup, 12+pickup])/24)
                result = self.section.velocity(section, strike*.001, pickup*.001, .001, frames)
                require(result.shape == target.shape and np.isfinite(result).all(), 'Invalid velocity')
                traces[strike, pickup] = result
                control.append(abs(target-bend))
                errors.append(abs(result-target))
        even, center, mirror, twist = [], [], [], []
        for (s, p), trace in traces.items():
            even.append(abs((trace+traces[-s, p])/2-bend))
            if p:
                mirror.append(abs(trace+traces[s, -p]-2*bend))
                twist.append(np.max(abs(trace-bend)))
            else:
                center.append(abs(trace-bend))
        return dict(traces=len(traces), control_error=float(np.max(control)),
                    velocity_error=float(np.max(errors)), even_error=float(np.max(even)),
                    center_error=float(np.max(center)), mirror_error=float(np.max(mirror)),
                    minimum_twist=float(min(twist)))
