"""Independent passive phase test and direct flute observations."""
from hashlib import sha256
import json
from math import tau
from pathlib import Path

import numpy as np
from scipy.optimize import bisect
from scipy.signal import lfilter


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
