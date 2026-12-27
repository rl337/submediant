"""Observe pressure and independent radiation in fixed local windows."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.bassoon_bell import TaperedReed, TaperVoice
from submediant.component_model import require


def observations(samples):
    windows = samples.reshape(8, 512)
    phase = np.outer(np.arange(512), [120, 240, 420, 1490])/48000
    spectrum = windows @ np.exp(-2j*np.pi*phase)/512
    rms = np.sqrt(np.mean(windows**2, axis=1))
    require(np.isfinite(samples).all() and (rms > 0).all(), 'Missing pressure or output')
    return np.column_stack((rms, spectrum.real, spectrum.imag))


def envelope(rows):
    amplitudes = np.hypot(rows[:, 1:5], rows[:, 5:])
    return amplitudes/np.linalg.norm(amplitudes)


OBSERVATIONS = {'taper_bell': ('pressure', 'nominal', 'shifted', 'reserve', 'motion', 'target_motion')}


class BassoonsActions:
    def __init__(self, voice: TaperVoice):
        self.voice = voice

    def taper_bell(self):
        raw = (Path(__file__).parents[1]/'fixtures/bassoons/windows.json').read_bytes()
        require(sha256(raw).hexdigest() ==
                '4bbc85349ead75b1cc1ad5f6a628105eeadb50ec4a0eb59eb44da1e7349ea735',
                'Changed bassoon controls')
        targets = json.loads(raw)
        reed = TaperedReed(48000, 400, .982, .6, .48, .7)
        errors, motion, reference, drift = [], [], [], []
        for hz in (240, 420, 315):
            pressure, output = self.voice.render(reed, np.full(4096, .78), hz)
            rows = np.array([observations(pressure), observations(output)])
            target = np.array(targets[str(hz)])
            errors.append(np.max(np.linalg.norm(rows-target, axis=2)/np.linalg.norm(target, axis=2)))
            if hz == 240:
                initial, source, actual = pressure.tobytes(), target, rows
            else:
                require(np.array_equal(source[0], target[0]), 'Changing reference pressure')
                drift.append(int(pressure.tobytes() != initial))
                reference.append(np.linalg.norm(envelope(target[1])-envelope(source[1])))
                motion.append(np.linalg.norm(envelope(rows[1])-envelope(actual[1])))
        return dict(pressure=max(drift), nominal=errors[0], shifted=errors[1], reserve=errors[2],
                    motion=min(motion), target_motion=min(reference))
