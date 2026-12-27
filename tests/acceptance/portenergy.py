"""Matched device paths and signed contact observations."""
from pathlib import Path
import json

import numpy as np

from submediant.audio_component import BlockOptions
from submediant.drum_drive import PortWork
from submediant.filter_transfer import ListeningPair

from .fidelity import _instrument, _part
from .playback import PlaybackSessions
from .bandwidth import hammer_measure
from .hammer import HammerSessions


def prepared(sessions, source, config_hook):
    path = Path(__file__).parents[1]/'fixtures/acceptance/fidelity'/f'{source}.json'
    case = json.loads(path.read_text())['steps'][0]['with']
    observed = set()
    device, config = _instrument(case['instrument'], case['values'][0], case['retained'],
                                 {}, observed, case['decode'])
    part = _part(device, case['pitch'], case['velocity'], 4800)
    return sessions.plan(config_hook(config), device, part, 4800, observed)


OBSERVATIONS = {
    'work_split': ('error_j', 'missed_j'),
    'listen_levels': ('error_db', 'peak', 'frames', 'distinct', 'delay_error'),
    'session_partition': ('changed', 'blocks', 'nonzero'),
}


class PortenergyActions:
    def __init__(self, work: PortWork, levels: ListeningPair, hammer: HammerSessions,
                 sessions: PlaybackSessions):
        self.work, self.levels = work, levels
        self.hammer, self.sessions = hammer, sessions

    def work_split(self, rate: int):
        force = np.tile([2., 3.], (3, 1))
        speed = np.array([[1., 0.], [-1., 1.], [0., -2.]])*rate/1000
        readings = self.work.exchange(force, speed, rate)
        measured = np.array([(r.delivered_j, r.returned_j, r.net_j) for r in readings])
        target = np.array([[.5, 1.5, -1], [2, 2, 0]])*.001
        return dict(error_j=abs(measured-target).max(),
                    missed_j=min(r.delivered_j-max(r.net_j, 0.) for r in readings))

    def prepare(self, factor):
        waves, rows = zip(*(hammer_measure(self.hammer, factor, alt) for alt in (False, True)))
        return self.levels.match(*waves), max(row['delay_error'] for row in rows)

    def listen_levels(self, factor: int):
        pair, delay = self.prepare(factor)
        a, b = np.linalg.norm(pair.astype(float), axis=1)
        return dict(error_db=abs(20*np.log10(a/b)), peak=abs(pair).max(), frames=pair.shape[1],
                    distinct=not np.array_equal(*pair), delay_error=delay)

    def session_partition(self, source: str):
        seen = []

        def sized(config):
            class Partition(config):
                def get_block_options(self): return BlockOptions(size)

                def get_spooling_executor_class(self):
                    class Observed(super().get_spooling_executor_class()):
                        def render(self, *args, **kwargs):
                            seen.append(self.blocks.frames)
                            return super().render(*args, **kwargs)
                    return Observed
            return Partition

        with prepared(self.sessions, source, lambda c: c).render() as base:
            pcm = base.pcm.tobytes()
        changes = 0
        for size in (509, 1021):
            s = prepared(self.sessions, source, sized)
            with s.renderer.render(s.song, s.studio, s.binding, s.plan, spool=True) as out:
                changes += out.pcm.tobytes() != pcm
        with prepared(self.sessions, source, lambda c: c).render() as final:
            changes += final.pcm.tobytes() != pcm
        return dict(changed=changes, blocks=seen == [509, 1021], nonzero=any(pcm))
