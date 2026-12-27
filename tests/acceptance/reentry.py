"""Observe ring state and emitted voltage against the isolated Aulos host."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.pipe_reentry import ReedRail, ReedVoice


def windows(pipe):
    angle = np.arange(128)*(2*np.pi/192)
    rows = []
    for channel in (pipe.sound, pipe.bell):
        blocks = channel[-512:].reshape(4, 128)
        rows.extend([np.linalg.norm(blocks, axis=1)/np.sqrt(128),
                     blocks@np.cos(angle)/128, -blocks@np.sin(angle)/128])
    return np.stack(rows, axis=1)


def difference(rows, target):
    return np.max(np.linalg.norm(rows-target, axis=1)/np.linalg.norm(target, axis=1))


OBSERVATIONS = {'pipe_reentry': ('error', 'cold_error', 'controls', 'gain')}


class ReentryActions:
    def __init__(self, rail: ReedRail):
        self.rail = rail

    def pipe_reentry(self, *, gap: int):
        raw = (Path(__file__).parents[1]/'fixtures/reentry/reed_windows.json').read_bytes()
        require(sha256(raw).hexdigest() ==
                '7f3e89a5420c35c9785ec70846eda908d465cee58f1a58e5cccec39038e62d8d',
                'Changed pipe re-entry measurements')
        ref = json.loads(raw)[str(gap)]
        voice = ReedVoice(48000, 250., .75, 32, 512, .8, .95, .93)
        attack = [True]*512
        pipe = self.rail.render(voice, [True]*1024+[False]*gap+attack)
        cold = self.rail.render(voice, attack)
        observed = [pipe.breath[-513], pipe.motion[-513], pipe.gain[-512]]
        target = np.asarray(ref['windows'])
        return dict(error=difference(windows(pipe), target),
                    cold_error=difference(windows(cold), target),
                    controls=max(abs(np.subtract(observed, ref['controls']))),
                    gain=pipe.gain[-512])
