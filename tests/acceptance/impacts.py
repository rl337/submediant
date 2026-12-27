"""Independent bar loading, pulse bandwidth and observable gain checks."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import RATE, require
from submediant.mallet_response_graph import contact_pulse


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures'/'impacts'/'reference.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            '19a06e845eb58a9f3c9a3003a429f1f3c9508ecc47316b203269ec2b3aab6ed1',
            'Changed impact capture')
    with np.load(path) as source:
        return {k: v.astype(float) for k, v in source.items()}


def relative(actual, expected):
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


def width(force):
    normalized = force*(.01*RATE/force.sum())
    spectrum = abs(np.fft.rfft(normalized, n=RATE))
    index = np.flatnonzero(spectrum < spectrum[0]/np.sqrt(2))[0]
    return index, abs(normalized.sum()/RATE-.01)


def axis_reference(t, side, axial, released):
    rates = np.array([300., 810., 1500.])
    signals = np.cos(2*np.pi*rates[:, None]*t)*np.exp(-(2+20*released)*t)
    return signals*np.array([1., side, axial])[:, None]


def coupled_reference(t):
    # Exact equal-frequency, equal-mass pair launched on the bar alone.
    cosine = np.cos(600*np.pi*np.sqrt([[.96], [1.04]])*t)
    return np.stack((cosine.mean(axis=0), (cosine[0]-cosine[1])*.5))
