"""Observe ideal bow contact, signed travel, coordination and free motion."""
from dataclasses import dataclass, replace
from itertools import product
import math

import numpy as np

from submediant.bow_motion import BowContact, BowMotion, BowPosition, BowTrace, ReturningBow
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import (
    BowDirection, BowedNote, BowedPerformer, BowStyle, BowTechnique, Excitation,
)
from submediant.bowed_physics import PhysicsHarmonicFactory, definition, scratch_model
from submediant.component_model import RATE, require
from submediant.phrase_directions import BeatClock

OBSERVATIONS = {
    'sustained_slip': ('stable', 'agreement', 'reference', 'lift_n', 'rms_delta_n',
                       'prescribed_tv', 'candidate_tv'),
    'hair_travel': ('end_mm', 'turns', 'overrun', 'partitions'),
    'hand_schedule': ('conflicts', 'lead_frames', 'travel_mm', 'angle_error_rad', 'load_error_n', 'partitions'),
    'bow_flight': ('flight_frames', 'pluck_frame', 'duty_error', 'state_error', 'beats_reset', 'partitions'),
}


@dataclass(frozen=True)
class ArcoControl:
    bow: BowTechnique = BowTechnique()


class SlipActions:
    def __init__(self, returning: ReturningBow, motion: BowMotion, performer: BowedPerformer,
                 prescribed: PhysicsHarmonicFactory):
        self.returning, self.motion = returning, motion
        self.performer, self.prescribed = performer, prescribed

    def sustained_slip(self, *, normal_n: list, speed_m_s: list, bridge_fraction: list,
                       impedance_ns_m: float, static: float, sliding: float,
                       period: int, references: list):
        contact = BowContact(impedance_ns_m, static, sliding)
        drives = list(product(normal_n, speed_m_s, bridge_fraction))
        coarse, fine = references
        require(period < coarse < fine, 'Expected two successive refinements')
        reference = [grid(contact, drives, steps) for steps in references]
        stable = matches = 0
        labels = []
        lift = rms = prescribed_tv = candidate_tv = 0.
        for (normal, speed, fraction), before, target in zip(drives, *reference, strict=True):
            instrument = definition(replace(scratch_model('cello'), bow_fraction=fraction))
            source = self.prescribed.create(instrument, instrument.strings[-1])
            _, weights = source.weights(ArcoControl())
            trace = self.returning.trace(contact, period, fraction, [speed] * (period * 31),
                                         [normal] * (period * 30) + [0.] * period)
            sample = measure(trace, period)
            labels.append(target.label)
            if before.label == target.label:
                stable += 1
                matches += int(sample.label == target.label)
            lift = max(lift, sample.lift_n)
            rms = max(rms, abs(sample.rms_n - target.rms_n))
            prescribed_tv = max(prescribed_tv, distance(shares(weights), target.shares))
            candidate_tv = max(candidate_tv, distance(sample.shares, target.shares))
        require(stable, 'No refinement-stable contacts')
        return dict(stable=stable, agreement=matches/stable, reference=''.join(labels),
                    lift_n=lift, rms_delta_n=rms, prescribed_tv=round(prescribed_tv, 5),
                    candidate_tv=candidate_tv)

    def _notes(self, gate, second, chord, reverse, quiet):
        cello = CelloDefinition('probe', 'Cello')

        def note(name, frame, string, strength, voice, up):
            technique = BowTechnique(string=f'string-{string}', stroke='back' if up else 'out',
                                     direction=BowDirection.UP if up else BowDirection.DOWN,
                                     style=BowStyle.SLUR)
            pitch = cello.strings[string-1].open_pitch.as_int() + (2 if name == 'a' else 3)
            return BowedNote(name, frame, gate, pitch, strength, voice, bow=technique)

        notes = (note('a', 0, 2, .8, 'solo', False),
                 note('b', 0 if chord else gate, second, .2 if quiet else .8,
                      'other' if chord else 'solo', reverse))
        a, b = self.performer.resolve(cello, notes, (), BeatClock(120))
        for planned, native in zip(notes, (a, b), strict=True):
            require((native.start_frame, native.duration_frames, native.velocity, native.bow.string,
                     native.gesture.direction, native.bow.pressure.as_dsp_float()) ==
                    (planned.start_frame, gate, planned.velocity, planned.bow.string,
                     planned.bow.direction.value, .6), 'Unexpected native bow plan')
        require((a.gesture.id == b.gesture.id) != reverse, 'Unexpected stroke split')
        return a, b

    def _travel(self, notes, start, speed, hair, block):
        state = BowPosition(start * RATE)
        a, b = notes
        # Simultaneous notes consume the same segment of hair only once.
        for note in ((a, b) if b.start_frame else (a,)):
            velocity = speed if note.gesture.direction == 'down' else -speed
            stop = note.start_frame + note.duration_frames
            while state.elapsed < stop:
                length = min(stop - state.elapsed, block - state.elapsed % block)
                expected = state.elapsed + length
                state = self.motion.move(state, velocity, hair, length)
                require(state.elapsed == expected, "Incorrect bow duration")
        return state

    def hair_travel(self, *, gate: int, style: str, start_mm: int,
                    speed_mm_s: int, hair_mm: int, blocks: list):
        require(style in ('slur', 'reverse', 'dip'), 'Invalid bow style')
        notes = self._notes(gate, 2, False, style == 'reverse', style == 'dip')
        results = [self._travel(notes, start_mm, speed_mm_s, hair_mm, block) for block in blocks]
        state = invariant(results)
        return dict(end_mm=state.scaled_mm/RATE, turns=state.turns, overrun=state.first_overrun or 0,
                    partitions=len(set(blocks)))

    def hand_schedule(self, *, gate: int, second: int, chord: bool, fingers: list,
                      landing: int, speed_mm_s: int, hair_mm: int, blocks: list,
                      angle_per_string_rad: float, max_rate_rad_s: float, minimum_lead_frames: int,
                      support_n_m: float, expected_angle_rad: float, expected_loads_n: list):
        a, b = self._notes(gate, second, chord, False, True)
        require(chord != b.crossing_from, 'Invalid crossing plan')
        handoff = b.incoming_transition
        require(chord or (handoff and handoff.stop-handoff.start == 216), "Unexpected handoff duration")
        first, last = (int(n.bow.string.split('-')[-1]) for n in (a, b))
        results = []
        for block in blocks:
            schedule = self.motion.coordinate(
                string_gap=abs(last-first), chord=a.start_frame == b.start_frame,
                fingers=tuple(fingers), handoff_frames=handoff.stop-handoff.start if handoff else 0,
                start_frame=b.start_frame, landing_frame=landing, angle_per_string_rad=angle_per_string_rad,
                max_rate_rad_s=max_rate_rad_s, minimum_lead_frames=minimum_lead_frames,
                normal_n=a.bow.pressure.as_dsp_float(), support_n_m=support_n_m)
            results.append((schedule, self._travel((a, b), 0, speed_mm_s, hair_mm, block)))
        schedule, state = invariant(results)
        return dict(conflicts=','.join(schedule.conflicts) or 'none', lead_frames=schedule.lead_frames,
                    travel_mm=state.scaled_mm/RATE, angle_error_rad=abs(schedule.angle_rad-expected_angle_rad),
                    load_error_n=math.dist(schedule.loads_n, expected_loads_n), partitions=len(set(blocks)))

    def bow_flight(self, *, height_m: float, gravity_m_s2: float, dwell: int, delay: int,
                   mode_hz: float, decay_per_s: float, blocks: list):
        flight = round(2 * math.sqrt(2 * height_m / gravity_m_s2) * RATE)
        lift = BowTechnique(string='string-2', style=BowStyle.SAUTILLE)
        pick = BowTechnique(string='string-2', excitation=Excitation.PIZZICATO)
        notes = (BowedNote('lift', 0, dwell, 45, .6, 'solo', bow=lift),
                 BowedNote('pick', dwell+flight+delay, 480, 45, .6, 'solo', bow=pick))
        a, b = self.performer.resolve(CelloDefinition('probe', 'Cello'), notes, (), BeatClock(120))
        require(a.bow.style == lift.style and b.bow.excitation == pick.excitation
                and a.bow.string == b.bow.string == lift.string, 'Invalid transfer plan')
        seconds = (flight + delay) / RATE
        errors = []
        for quadrant, initial in enumerate((1, 1j, -1, -1j)):
            theta = quadrant * math.pi / 2 + math.tau * mode_hz * seconds
            reference = math.exp(-decay_per_s * seconds) * complex(math.cos(theta), math.sin(theta))
            results = []
            for block in blocks:
                frames = self.motion.flight(height_m, gravity_m_s2, RATE)
                state = initial
                for offset in range(0, frames+delay, block):
                    state = self.motion.advance(state, min(block, frames+delay-offset), mode_hz, decay_per_s)
                results.append((frames, state))
            frames, state = invariant(results)
            errors.append(abs(state-reference))
        pluck = a.duration_frames + frames + delay
        require(pluck == b.start_frame, 'Landing missed the native pluck')
        duty = a.duration_frames / (a.duration_frames+frames)
        return dict(flight_frames=frames, pluck_frame=pluck, duty_error=abs(duty-dwell/(dwell+flight)),
                    state_error=max(errors), beats_reset=max(errors) < abs(reference),
                    partitions=len(set(blocks)))


def invariant(results):
    require(results and all(value == results[0] for value in results), 'Partition-dependent motion')
    return results[0]


@dataclass(frozen=True)
class SlipSample:
    label: str
    rms_n: float
    lift_n: float
    shares: np.ndarray | None


def shares(coefficients):
    powers = np.abs(coefficients[:8]) ** 2
    require(powers.shape == (8,) and np.isfinite(powers).all(), 'Invalid harmonic weights')
    return powers / powers.sum() if powers.sum() > 1e-24 else None


def distance(power, target):
    require(power is not None and target is not None, 'Unavailable harmonic comparison')
    return float(np.abs(power-target).sum()/2)


def measure(trace, period):
    for signal in (trace.bridge_n, trace.relative_m_s, trace.tangential_n):
        require(signal.shape == (31*period,) and np.isfinite(signal).all(), 'Invalid bow trace')
    window = slice(9*period, 30*period)
    slip = np.abs(trace.relative_m_s) > 1e-9
    starts = slip & ~np.roll(slip, 1)
    counts = starts[window].reshape(21, period).sum(axis=1)
    total = counts.sum()
    if total < 11:
        label = 'N'
    elif 19 <= total <= 23 and np.count_nonzero(counts == 1) >= 18:
        label = 'O'
    else:
        label = 'M' if total > 23 else 'I'
    bridge = trace.bridge_n[window]
    spectrum = np.fft.rfft(bridge)/len(bridge)
    return SlipSample(label, math.sqrt(np.mean(bridge**2)),
                      float(np.max(np.abs(trace.tangential_n[30*period:]))), shares(spectrum[21::21]))


def grid(contact, drives, period):
    """Independent centered displacement differences at unit Courant number."""
    impedance = contact.impedance_ns_m
    normal, speed, fractions = np.array(drives).T
    points = (np.arange(len(drives)), np.rint(fractions * period / 2).astype(int))
    previous = np.zeros((len(drives), period//2 + 1))
    current = previous.copy()
    traces = np.empty((len(drives), 3, period*31))
    for i in range(period*31):
        nxt = np.zeros_like(current)
        nxt[:, 1:-1] = current[:, :-2] + current[:, 2:] - previous[:, 1:-1]
        demand = 2 * impedance * (speed - (nxt[points] - previous[points])/2)
        if i == period*30:
            normal.fill(0.)
        reaction = np.where(abs(demand) <= normal*contact.static, demand,
                            np.sign(demand)*normal*contact.sliding)
        nxt[points] += reaction/impedance
        traces[:, 0, i] = impedance * current[:, 1]
        traces[:, 1, i] = speed - (nxt[points] - previous[points])/2
        traces[:, 2, i] = reaction
        previous, current = current, nxt
    return [measure(BowTrace(*row), period) for row in traces]
