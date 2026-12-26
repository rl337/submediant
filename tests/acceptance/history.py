"""Replay wear and contact changes against stationary instrument responses."""
from dataclasses import replace

import numpy as np

from submediant.audio_component import BlockOptions
from submediant.component_model import require
from submediant.contact_history import Attachment, DelayFactory, DrivenResponse
from submediant.wind_feedback import WaveSeparator
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.luthier_design import FamilyDesigner
from submediant.luthier_fault import BoundedSwitch, FaultChange, SmoothSwitch
from submediant.luthier_strings import InstrumentCondition
from submediant.performance_model import Note
from submediant.sonic_model import SonicModel, SonicNote
from submediant.struck_bar_response import EffectiveMode, StruckBarResponse

from .strings import StringSessions


def endpoints(sessions, domain):
    model = GuitarPhysicsModel()
    notes = (Note('lead', 0, 4800, model.tuning[0], .45, 'string-1'),)
    mint = InstrumentCondition()
    worn = replace(mint, **{domain: 1.})
    a, b = [sessions.bank(model, cond).process(notes, {}, 7400).outputs['out']
            for cond in (mint, worn)]
    return model, notes, mint, worn, a, b


def sustained(trace):
    return np.convolve(trace, np.ones(1200)/48.)[:len(trace)]


def splice(a, b, frame):
    return float(abs(b[frame]-a[frame]))


OBSERVATIONS = {
    'bound_load': ('cases', 'wins', 'max_ratio', 'excess', 'valid', 'control_error'),
    'reorder_parts': ('guitar_cases', 'bar_cases', 'stable', 'mint', 'distinct'),
    'switch_load': ('abrupt', 'driven_abrupt', 'step', 'driven_step', 'improved', 'error', 'baseline_error', 'loaded_improved', 'pluck_improved'),
    'replay_attachment': ('replayed', 'identities', 'reversed'),
    'mute_and_bend': ('error', 'frozen_error', 'reset_error', 'bend_error'),
    'split_pulse': ('peak_error', 'lag', 'reversed_error', 'passes'),
}


class HistoryActions:
    def __init__(self, sessions: StringSessions, designer: FamilyDesigner, response: DrivenResponse,
                 delays: DelayFactory, waves: WaveSeparator, switch: SmoothSwitch,
                 optimizer: BoundedSwitch):
        self.optimizer = optimizer
        self.sessions, self.designer, self.response = sessions, designer, response
        self.delays, self.waves, self.switch = delays, waves, switch

    def reorder_parts(self, *, seed: int, courses: list, pitches: list):
        model = GuitarPhysicsModel()
        notes = tuple(Note(f'lead-{i}', 0, 1200, model.tuning[i-1], .3, f'string-{i}') for i in courses)
        bars = tuple(SonicNote(p, StruckBarResponse(
            (EffectiveMode(440.*2**((p-69)/12), .4, .6),), .0001, 'synthetic')) for p in pitches)

        def measure(cond, guitar, reverse):
            if guitar:
                events = notes[::-1] if reverse else notes
                return self.sessions.bank(model, cond).process(events, {}, 3800).outputs['out']
            events = bars[::-1] if reverse else bars
            # Resolve each part on request, before a full model can sort the notes.
            results = {}
            for note in events:
                source = SonicModel('bars', (note,), '0'*64, 'synthetic')
                results[note.pitch] = self.designer.bars(source, cond).notes[0].response
            return tuple(results[p] for p in pitches)

        stable = mint = distinct = True
        counts = [0, 0]
        for guitar in (True, False):
            for domain in ('tuning', 'loss', 'exciter', 'structure', 'noise'):
                if domain == 'noise' and not guitar:
                    continue
                levels = []
                for severity in (0., .5, 1.):
                    condition = InstrumentCondition(seed=seed, **{domain: severity})
                    sample = measure(condition, guitar, False)
                    stable &= np.array_equal(sample, measure(condition, guitar, True))
                    distinct &= all(not np.array_equal(sample, other) for other in levels)
                    levels.append(sample)
                    counts[int(guitar)] += 1
                mint &= np.array_equal(levels[0], measure(InstrumentCondition(seed=19), guitar, False))
        return dict(guitar_cases=counts[1], bar_cases=counts[0], stable=stable, mint=mint, distinct=distinct)

    def switch_load(self, *, domain: str, start: int, span: int, expected_splice: float, expected_driven: float):
        model, notes, mint, worn, a, b = endpoints(self.sessions, domain)
        bank = self.sessions.bank(model, mint, FaultChange(worn, start, span))
        actual = bank.process(notes, {}, len(a)).outputs['out']
        split = np.concatenate([part.outputs['out'] for part in bank.audio_blocks(
            notes, {}, len(a), BlockOptions(127))])
        drive = np.ones(1200)/48
        response = self.response.transition(drive, a, b, start, span)
        ticks = np.arange(len(a))
        expected = np.sin(np.pi*.5*np.clip((ticks-start)/span, 0, 1))**2
        weights = self.switch.weights(ticks, start, span)

        def running(x):
            total = np.cumsum(x)/48
            total[1200:] -= total[:-1200].copy()
            return total

        x, y = sustained(a), sustained(b)
        require(np.any(a[start:start+span]) and np.any(x[start:start+span]), 'Inactive contact')
        error = max(np.max(abs(actual-split)), np.max(abs(actual-(a+expected*(b-a)))),
                    np.max(abs(response-((1-expected)*running(a)+expected*running(b)))))
        abrupt, driven = splice(a, b, start), splice(x, y, start)
        step, loaded = [np.max(abs(np.diff(weights)*delta[1:])) for delta in (b-a, y-x)]
        return dict(abrupt=abrupt, driven_abrupt=driven, step=step, driven_step=loaded,
                    pluck_improved=bool(step < abrupt), loaded_improved=bool(loaded < driven),
                    baseline_error=max(abs(abrupt-expected_splice), abs(driven-expected_driven)),
                    improved=bool(step < abrupt and loaded < driven), error=error)

    def replay_attachment(self, *, forces: list):
        record = Attachment('bridge', 'board', 'spruce', tuple(forces), 24000)
        replay = Attachment.decode(record.encode())
        reverse = replace(record, donor='board', receiver='bridge')
        variants = (record, reverse, replace(record, material='steel'),
                    replace(record, force_n=tuple(reversed(forces))))
        return dict(replayed=record == replay and np.array_equal(replay.loads()['board'], forces)
                    and np.array_equal(replay.loads()['bridge'], -np.array(forces)),
                    identities=len({x.digest for x in variants}),
                    reversed=all(np.array_equal(v, -reverse.loads()[k]) for k, v in replay.loads().items()))

    def mute_and_bend(self, *, feedback: float):
        audible, muted, frozen = [self.delays.create(12, 3, feedback) for _ in range(3)]
        expected = np.zeros(12)
        expected[3::3] = (1, feedback, feedback**2)
        silent = expected.copy()
        silent[2:6] = 0
        direct, heard, paused = [], [], []
        for i in range(12):
            drive = float(i == 0)
            direct.append(audible.tick(drive))
            heard.append(muted.tick(drive, muted=2 <= i < 6))
            paused.append(0. if 2 <= i < 6 else frozen.tick(drive))
        muted.assign(3)
        muted.bend(5, 4)
        delays, residual = [], []
        for _ in range(12):
            residual.append(muted.tick(0.))
            delays.append(muted.delay)
        return dict(error=max(np.max(abs(direct-expected)), np.max(abs(heard-silent))),
                    frozen_error=np.max(abs(paused-silent)), reset_error=np.max(np.abs(residual)),
                    bend_error=np.max(abs(np.asarray(delays[:4])-[3.5, 4, 4.5, 5])))

    def split_pulse(self, *, width: int, outgoing: float, reflection: float):
        def waves(t, x):
            return np.array([outgoing*np.exp(-.5*((t-x-70)/width)**2),
                             reflection*np.exp(-.5*((t+x-110)/width)**2)])

        truth = waves(np.arange(288), 0.)
        pressure = np.column_stack([waves(np.arange(289)-.5, x).sum(axis=0)
                                    for x in (-.5/.975, .5/.975)])
        z = 1.18*349.5/(np.pi*.0095**2)
        flow = (truth[0]-truth[1])/z

        def estimate(q):
            r = self.waves.separate(pressure, q, z)
            return np.stack((r.outgoing_pa, r.incoming_pa))

        result = estimate(flow)
        error = np.max(abs(result-truth))
        lag = max(abs(np.argmax(abs(x))-np.argmax(abs(y)))
                  for x, y in zip(truth, result) if x.any())
        return dict(peak_error=error, lag=int(lag), reversed_error=np.max(abs(estimate(-flow)-truth)),
                    passes=bool(error <= .005 and lag == 0))

    def bound_load(self, *, domain: str, starts: list, baseline: list, span: int, cap: float):
        _, _, _, _, a, b = endpoints(self.sessions, domain)
        ratios, errors, excess = [], [], []
        valid = True
        weights = self.switch.weights(np.arange(span+1), 0, span)
        for start, controls in zip(starts, baseline, strict=True):
            for (x, y), (abrupt, cosine) in zip(((a, b), (sustained(a), sustained(b))), controls, strict=True):
                distance = abs((x-y)[start+1:start+span+1])
                require(len(distance) == span and min(distance) > 0 and abrupt > 0, 'Unresolved control')
                errors.extend([abs(abrupt-splice(x, y, start)), abs(cosine-max(np.diff(weights)*distance))])
                curve = self.optimizer.weights(distance.copy(), cap)
                jumps = np.diff(np.r_[0., curve])
                peak = max(jumps*distance)
                # At a proposed peak each increment is independently bounded.
                capacity = np.minimum(peak/distance, cap).sum()
                lower = np.minimum(.99*peak/distance, cap).sum()
                valid &= bool(curve[-1] == 1 and jumps.min() >= -1e-14 and jumps.max() <= cap+1e-14
                              and abs(capacity-1.) <= 1e-9 and lower < 1.)
                ratios.append(peak/abrupt)
                excess.append(peak-cosine)
        return dict(cases=len(ratios), wins=sum(int(r < 1) for r in ratios), max_ratio=max(ratios),
                    excess=max(excess), valid=valid, control_error=max(errors))
