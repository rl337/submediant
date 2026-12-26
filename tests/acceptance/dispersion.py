"""Cross-check external impulse measurements before scoring local estimators."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from submediant.component_model import RATE, require


def references():
    path = Path(__file__).resolve().parents[1]/'fixtures'/'filters'/'dispersion.json'
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == '5b100c5e48777e50d562f09108935f359dc66406c5bb8f59926c34326b4f8acf',
            'Changed diff-apf capture')
    for coefficient, echo, unmasked, phase, delay in json.loads(raw):
        yield (coefficient, echo, np.array(unmasked), np.asarray(phase, dtype=float),
               np.asarray(delay, dtype=float))


def validate(coefficient, echo, raw, phase, delay):
    w = 2*np.pi*np.arange(len(phase))/512
    z = np.exp(-1j*w)
    a = coefficient
    transfer = (z**7 if a is None else (a+z)/(1+a*z)) * (1+echo*z**16)
    lag = 7. if a is None else (1-a*a)/(1+a*a+2*a*np.cos(w))
    expected = (np.broadcast_to(lag, w.shape) + (8 if echo else 0))/RATE
    dw = 2*np.pi*RATE/512
    require(np.flatnonzero(np.isnan(phase)).tolist() == ([16, 48] if echo else []),
            'Incorrect notch mask')
    centers = np.isfinite(phase[:-2]+phase[1:-1]+phase[2:])
    require(np.array_equal(np.isfinite(delay), np.r_[False, centers, False]),
            'Difference crossed an unresolved bin')
    phase_error = np.nanmax(abs(np.angle(transfer*np.exp(-1j*phase))))
    lag_error = np.nanmax(abs(delay-expected))
    require(phase_error <= 1e-9 and lag_error <= 1e-6, 'Unqualified phase reference')
    raw_error = np.max(abs((raw[:-2]-raw[2:])/(2*dw)-expected[1:-1])) if echo else 0.
    return float(phase_error), float(lag_error), float(raw_error)
