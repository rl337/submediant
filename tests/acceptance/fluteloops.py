"""Independent passive phase test and direct flute observations."""
from hashlib import sha256
import json
from math import tau
from pathlib import Path

import numpy as np
from scipy.optimize import bisect
from scipy.signal import lfilter

from submediant.flute_loop import LoopClock, ReflectedJet, Reflection, SplitJet, SplitReturn


def reference(n, corrected, blocker, jet):
    impulse = np.zeros(8192)
    impulse[1+jet] = 1.
    for delay in (n/2, n/2-int(corrected)):
        shifted = np.roll(impulse, int(delay))
        impulse = shifted if n%2 == 0 else (shifted+np.roll(shifted, 1))/2
    if blocker:
        impulse = lfilter([1., -1.], [1., -.995], impulse)
    indices = np.flatnonzero(impulse)
    def residual(period):
        return impulse[indices]@np.sin(tau*indices/period)
    return bisect(residual, n*.9, n*1.3)


def captures():
    data = (Path(__file__).parents[1]/'fixtures/fluteloops/windows.json').read_bytes()
    if sha256(data).hexdigest() != 'dd5c657c9ef9c0a706f6ea9699e3c194695f336fcbcd67b4043cb4aa702de143':
        raise ValueError('Changed flute reference')
    return np.asarray(json.loads(data))


def compare(waves, tables):
    errors = []
    for wave, table in zip(waves, tables, strict=True):
        rows = wave.reshape(16, 256)
        bins = np.fft.rfft(rows, axis=1)[:, (1, 3, 7)]/256
        observed = np.column_stack([np.sqrt((rows**2).mean(axis=1)), bins.real, bins.imag])
        errors.extend(np.linalg.norm(observed-table, axis=1)/np.linalg.norm(table, axis=1))
    contrast = np.linalg.norm(tables[-1]-tables[0])/np.linalg.norm(tables[-1])
    return dict(relative=max(errors), contrast=contrast)


OBSERVATIONS = {
    'passive_clock': ('error', 'raw', 'compensated', 'blocker', 'jet'),
    'reflection_delay': ('relative', 'contrast'),
    'split_pressure': ('relative', 'contrast'),
}


class FluteloopsActions:
    def __init__(self, clock: LoopClock, reflected: ReflectedJet, split: SplitJet):
        self.clock, self.reflected, self.split = clock, reflected, split

    def passive_clock(self):
        errors, raw, compensated, blockers, jets = [], [], [], [], []
        for n in (80, 101, 116):
            for correction in (False, True):
                results = {}
                for blocker in (False, True):
                    for lag in (0, 12):
                        actual = self.clock.period(n, correction, .995 if blocker else None, lag)
                        errors.append(abs(actual-reference(n, correction, blocker, lag)))
                        results[blocker, lag] = actual
                dry = results[False, 0]
                if correction:
                    compensated.append(abs(dry-n))
                else:
                    raw.append(abs(dry-n-1))
                blockers.append(dry-results[True, 0])
                jets.append(abs(results[False, 12]-dry-12))
        return dict(error=max(errors), raw=max(raw), compensated=max(compensated),
                    blocker=min(blockers), jet=max(jets))

    def reflection_delay(self):
        drive = (np.random.RandomState(13).uniform(size=4096)-.5)*2*.1
        waves = [self.reflected.render(Reflection(80, delay, .5), drive) for delay in (20, 31)]
        return compare(waves, captures()[:2])

    def split_pressure(self):
        rate = 44100
        t = np.arange(4096)/rate
        gate = np.minimum(1., t/.05)
        # The host's random sign shadows its outer value, leaving positive breath.
        drive = (gate-.1*np.maximum(0., (t-.05)/.1))*1.008
        period = rate*(1/440+440/12e6-drive/20000)-9
        waves = [self.split.render(SplitReturn(.4, gain, 3000., .707, .995),
                                   drive, period, gate, rate) for gain in (.4, .23, .31)]
        return compare(waves, captures()[2:])
