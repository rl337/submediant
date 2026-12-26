"""Measure nested piano stages without charging contact time to the wires."""
import json
from hashlib import sha256
from pathlib import Path
from collections import Counter
from time import perf_counter_ns

from submediant.piano_equipment import PianoAudio

from submediant.component_model import require

from .fidelity import StudioBench, _errors
from .playback import PlaybackSessions


class StageSessions(PlaybackSessions):
    def __init__(self):
        self.elapsed = Counter()

    def plan(self, config, instrument, part, frames, observed):
        elapsed = self.elapsed

        def timed(stage, method):
            def measure(audio, *args, **kwargs):
                start = perf_counter_ns()
                result = method(audio, *args, **kwargs)
                elapsed[stage] += perf_counter_ns() - start
                return result
            return measure

        class Measured(PianoAudio):
            _wire_bridge = timed('wire', PianoAudio._wire_bridge)
            _contact_force = timed('hammer', PianoAudio._contact_force)
            _receiver = timed('sympathy', PianoAudio._receiver)
            _routes = timed('sympathy', PianoAudio._routes)
            _board_kernel = timed('radiation', PianoAudio._board_kernel)
            _radiate = timed('radiation', PianoAudio._radiate)

        class Instrumented(config):
            def get_piano_factory_class(self):
                class Factory(super().get_piano_factory_class()):
                    def create(self, definition):
                        observed.add(definition.profile.partials)
                        return Measured(definition, self.options)
                return Factory

        return super().plan(Instrumented, instrument, part, frames, observed)


class StageBench(StudioBench):
    def __init__(self, sessions: StageSessions):
        super().__init__(sessions)

    def piano(self, pitch):
        self.sessions.elapsed.clear()
        row, timing = self.capture('piano', pitch, .45, .009, 18, False)
        stages = self.sessions.elapsed.copy()
        stages['wire'] -= stages['hammer']
        return row, timing, dict(stages)


DIGESTS = {
    'full': '91dc7c6bdef81e1497a9a2ecd2ca29187f76dcd940323f8efef0f3caeaad745f',
    'profile': 'ac70fcb4a1ef75990eb5a262a7ccaa46203809f43386ddd4326d1865f15a738a',
    'retry': 'eff95f0c9119ed964849977c3b0651ec9e185303a2c9cfa804d6a36082da0218',
}


def observations(name, kind, pitch, velocity):
    raw = (Path(__file__).resolve().parents[1]/'fixtures/playback'/(name+'.jsonl')).read_bytes()
    require(sha256(raw).hexdigest() == DIGESTS[name], 'Changed timing archive')
    return [r for r in map(json.loads, raw.splitlines())
            if (r['kind'], r['pitch'], r['velocity']) == (kind, pitch, velocity)]


OBSERVATIONS = {
    'profile_piano': ('wire_wins', 'radiation_wins', 'same_audio', 'covered'),
    'balanced_sessions': ('slow', 'full', 'small', 'pairs', 'signal_error', 'edit_error'),
}


class StagesActions:
    def __init__(self, measured: StageBench, bench: StudioBench):
        self.measured, self.bench = measured, bench

    def profile_piano(self, *, pitch: int):
        runs = observations('profile', 'piano', pitch, .45)
        live, timing, current = self.measured.piano(pitch)
        require(len(runs) == 4 and [bool(r['stages']) for r in runs] == [False, True, True, False],
                'Incomplete overhead comparison')
        stages = [r['stages'] for r in runs if r['stages']]
        covered = all(set(s) == {'wire', 'hammer', 'sympathy', 'radiation'} and
                      min(s.values()) > 0 and sum(s.values()) <= t
                      for s, t in [(current, timing['render_ns'])] +
                      [(r['stages'], r['render_ns']) for r in runs if r['stages']])
        winners = [max(s, key=s.get) for s in stages]
        return dict(wire_wins=winners.count('wire'), radiation_wins=winners.count('radiation'),
                    same_audio=all(r['wav'] == live.wav and live.budget == r['budget'] for r in runs),
                    covered=covered)

    def balanced_sessions(self, *, kind: str, pitch: int, velocity: float, values: list, reduced: int):
        baseline = observations('full', kind, pitch, velocity)
        archive = observations('retry', kind, pitch, velocity)
        require(len(values) == len(baseline) == 2 and len(archive) == 8, 'Missing edit')
        full = baseline[0]['budget']
        rows, slow = [], 0
        for i, value in enumerate(values):
            group = archive[i*4:i*4+4]
            require([r['budget'] for r in group] == [full, reduced, reduced, full] and reduced < full
                    and group[0]['render'] != group[1]['render'], 'Unbalanced controls')
            for j, count in enumerate((None, reduced)):
                row, _ = self.bench.capture(kind, pitch, velocity, value, count, False)
                rows.append(row)
                for r in [group[j], group[3-j]] + ([] if j else [baseline[i]]):
                    require(r['setting'] == value and r['wav'] == row.wav and r['gesture'] == row.gesture
                            and r['budget'] == row.budget and r['render'] == group[j]['render']
                            and min(r['build_ns'], r['render_ns']) > 0, 'Unpaired session')
                    slow += int(j == 1 and r['build_ns']+r['render_ns'] > 2_000_000_000)
        a, c, b, d = rows
        require(a.wav != b.wav and c.wav != d.wav and a.render != c.render and b.render != d.render,
                'Missing edit or reduction')
        signal, edit = _errors((a, b, c, d), 'pcm16')
        return dict(slow=slow, full=full, small=reduced, pairs=len(archive)//2,
                    signal_error=signal, edit_error=edit)
