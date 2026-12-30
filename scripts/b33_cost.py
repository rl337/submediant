"""Freeze before implementation with freeze, then run paired after implementation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns
import tracemalloc

import numpy as np
from pyiv import get_injector

from acceptance.fidelity import StudioBench
from acceptance.playback import PlaybackSessions
from acceptance.ports import contact_points, mobility
from acceptance.stages import observations
from submediant.luthier_bridge import BridgeAssembler, Soundboard
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_sparse_bridge import MomentBridge
from submediant.piano_equipment import PianoAudio, PianoFactory


def digest(x):
    return sha256(np.asarray(x).tobytes()).hexdigest()


class BenchSessions(PlaybackSessions):
    def __init__(self, audio, instrumented):
        self.audio, self.instrumented = audio, instrumented
        self.elapsed = Counter()
        self.arrays = {}

    def plan(self, config, instrument, part, frames, observed):
        elapsed, paths, audio = self.elapsed, self.arrays, self.audio
        def clock(stage, method):
            def measured(device, *args, **kwargs):
                start = perf_counter_ns()
                result = method(device, *args, **kwargs)
                elapsed[stage] += perf_counter_ns() - start
                if stage == 'kernel':
                    paths['kernel'] = result
                return result
            return measured

        if self.instrumented:
            class Measured(audio):
                _wire_bridge = clock('wire', audio._wire_bridge)
                _contact_force = clock('hammer', audio._contact_force)
                _routes = clock('sympathy', audio._routes)
                _receiver = clock('sympathy', audio._receiver)
                _board_kernel = clock('kernel', audio._board_kernel)
                _radiate = clock('convolve', audio._radiate)

                def block_state(self, *args):
                    state = super().block_state(*args)
                    paths.update(direct=state.direct, sympathetic=state.sympathetic)
                    return state
            audio = Measured

        class Factory(PianoFactory):
            def create(self, definition):
                observed.add(definition.profile.partials)
                return audio(definition, self.options)

            def implementation_identity(self):
                native = super().implementation_identity()
                return native if audio.implementation_id == PianoAudio.implementation_id else (*native, audio.implementation_id)

        class Selected(config):
            def get_piano_factory_class(self):
                return Factory
        return super().plan(Selected, instrument, part, frames, observed)


def piano(pitch, audio, instrumented):
    sessions = BenchSessions(audio, instrumented)
    row, timing = StudioBench(sessions).capture('piano', pitch, .45, .009, 18, False)
    stages = sessions.elapsed
    if instrumented:
        stages['wire'] -= stages['hammer']
        assert len(stages) == 5 and min(stages.values()) > 0 and sum(stages.values()) <= timing['render_ns']
    frames = row.signals['master'].shape[-1]
    assert frames == 4800 + row.definition.tail_frames and row.signals['master'][4800:].any()
    assert row.budget == 18 and all(row.wav == r['wav'] for r in observations('profile', 'piano', pitch, .45))
    data = dict(wav=row.wav, frames=frames, gesture=row.gesture,
                signals={k: digest(v) for k, v in row.signals.items()},
                paths={k: digest(v) for k, v in sessions.arrays.items()})
    print(json.dumps(dict(pitch=pitch, backend=audio.implementation_id, render=row.render, stages=stages,
                          **timing, **data)), flush=True)
    return data


def assembler(implementation):
    class Selected(FamilyCandidateConfig):
        def get_bridge_assembler_class(self): return implementation
    return get_injector(Selected()).inject(BridgeAssembler)


def bridge(system, pitches):
    start = process_time_ns()
    response = mobility(system, pitches)
    cost = process_time_ns() - start
    values = dict(fields=[digest(getattr(system, k)) for k in ('mass','stiffness','damping','ports')],
                  response=digest(response), norm=float(np.linalg.norm(response)))
    assert values['norm'] > 0
    return values, response, cost


PITCHES = [(82,110,147), (330,440,587), (1320,1760,2349)]


def controls(pitches):
    strings = contact_points(pitches)
    return [(assembler(cls), Soundboard(pins=count), strings)
            for cls,count in ((BridgeAssembler,64), (MomentBridge,9))]


def freeze():
    data = {}
    for pitch in (60, 67):
        data[str(pitch)] = piano(pitch, PianoAudio, True)
    for pitches in PITCHES:
        readings = []
        for model, board, strings in controls(pitches):
            values, _, cost = bridge(model.assemble(board, strings), pitches)
            print(model.implementation_id, pitches, values, cost, flush=True)
            readings.append(values)
        data[str(pitches)] = readings
    return data


def paired_piano(reference):
    from submediant.piano_panel_radiation import GroupedPanelTransfer

    class GroupedPiano(PianoAudio):
        implementation_id = GroupedPanelTransfer.implementation_id

        def _board_kernel(self):
            profile = self.profile.action.radiation
            assert profile is not None
            return GroupedPanelTransfer.kernel(profile)

    pair = [(PianoAudio, False), (PianoAudio, True), (GroupedPiano, True), (GroupedPiano, False)]
    for pitch in (60, 67):
        for audio, instrumented in pair + pair[::-1]:
            data = piano(pitch, audio, instrumented)
            expected = reference[str(pitch)]
            assert data == (expected if instrumented else dict(expected, paths={}))


def timed(case):
    model, board, strings = case
    start = process_time_ns()
    system = model.assemble(board, strings)
    elapsed = process_time_ns() - start
    return elapsed, system


def allocation(case, warm):
    model, board, strings = case
    tracemalloc.start()
    try:
        if warm:
            model.assemble(board, strings)
            tracemalloc.reset_peak()
        system = model.assemble(board, strings)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def paired_bridge(reference):
    from submediant.luthier_sparse_bridge import PreparedMomentBridge

    for pitches in PITCHES:
        dense, cubic = controls(pitches)
        def candidate():
            return assembler(PreparedMomentBridge), cubic[1], cubic[2]
        warm = candidate()
        for case in (dense, cubic, warm):
            timed(case)
        measurements = {}
        for name, source in [('cubic', cubic), ('cold', None), ('warm', warm)]:
            times = [[], []]
            peaks = [[], []]
            for i in range(9):
                cases = (dense, source or candidate())
                for j in (i%2, 1-i%2):
                    elapsed, _ = timed(cases[j])
                    times[j].append(elapsed)
            for i in range(9):
                cases = (dense, candidate() if name != 'cubic' else cubic)
                for j in (i%2, 1-i%2):
                    peaks[j].append(allocation(cases[j], j == 1 and name == 'warm'))
            responses = []
            sweep_ns = []
            for j, case in enumerate((dense, source or candidate())):
                _, system = timed(case)
                values, response, cost = bridge(system, pitches)
                assert values == reference[str(pitches)][j]
                responses.append(response)
                sweep_ns.append(cost)
            error = float(np.linalg.norm(responses[1]-responses[0])/np.linalg.norm(responses[0]))
            measurements[name] = dict(cpu_ns=list(map(median,times)), peak_bytes=list(map(median,peaks)),
                                      sweep_ns=sweep_ns, error=error)
        print(json.dumps(dict(pitches=pitches, comparisons=measurements)), flush=True)


# Exploratory sensitivity requested after the paired session. Retain all timings.
def window_sensitivity():
    from submediant.luthier_sparse_bridge import PreparedMomentBridge
    for pitches in PITCHES:
        dense, cubic = controls(pitches)
        warm = (assembler(PreparedMomentBridge), *cubic[1:])
        for case in (dense, cubic, warm):
            timed(case)
        for name, source in [('cubic', cubic), ('cold', None), ('warm', warm)]:
            samples = [[], []]
            for i in range(9):
                for j in (i%2, 1-i%2):
                    model, board, strings = dense if j == 0 else (source or warm)
                    if j == 1 and source is None:
                        models = [assembler(PreparedMomentBridge) for _ in range(100)]
                    else:
                        models = [model]*100
                    start = process_time_ns()
                    for selected in models:
                        selected.assemble(board, strings)
                    samples[j].append((process_time_ns() - start)/100)
            print(json.dumps(dict(pitches=pitches, variant=name, windows_ns=samples,
                                  medians=list(map(median,samples)))), flush=True)


if __name__ == '__main__':
    mode, filename = sys.argv[1:]
    if mode == 'freeze':
        with Path(filename).open('x') as fh:
            json.dump(freeze(), fh, sort_keys=True)
    elif mode == 'paired':
        reference = json.loads(Path(filename).read_text())
        paired_piano(reference)
        paired_bridge(reference)
    elif mode == 'sensitivity':
        window_sensitivity()
    else:
        raise ValueError(mode)
