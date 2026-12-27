"""Check aligned displacement, work, feedback and steady branches."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require


def capture(name):
    path = Path(__file__).resolve().parents[1]/'fixtures/grazing/targets.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            '961bae208aa2a95bf340668829e37484da04edf8b11c84143fc366b5737fc2a4',
            'Changed feedback controls')
    with np.load(path) as source:
        return source[name]


def relative(trace, target):
    require(trace.shape == target.shape and np.isfinite(trace).all()
            and np.linalg.norm(target) > 0, 'Invalid feedback trace')
    return np.linalg.norm(trace-target)/np.linalg.norm(target)


def energy(x, speed):
    return .001*((2*np.pi*220*x)**2+speed**2)


def switches(x):
    return np.flatnonzero(np.diff(np.sign(x)))+1
