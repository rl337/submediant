"""Uncoupled decay, scalar impedance elimination and direct bank controls."""
from hashlib import sha256
from math import tau
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.guitar_scale import BridgeLoad, BridgeMode, StringCourse


def pole_reference(body_hz):
    course = StringCourse(.65, .004, .0004, 2e11, .002)
    body = BridgeMode(body_hz, .05, 80., (.65, 0., 0., 0., 0., 0.))
    scalar = BridgeLoad((body,)).decay(course, 0, 0, 1, 220.)
    string = [1., 2., (tau*220)**2]
    support = [1., tau*body_hz/80, (tau*body_hz)**2]
    determinant = np.convolve(string, support)
    shear = .65*.004*(tau*220)**2*.65/np.pi
    determinant[-1] -= shear**2/(.004*.65/2*.05)
    roots = np.roots(determinant)
    positive = roots[roots.imag > 0]
    return body, scalar, positive[np.argsort(positive.imag)]


def branches(long, raised):
    if long:
        return tuple(((230., 2.), (215., 40. if i == raised else 2.)) for i in range(2))
    return () if raised is None else (((221., 40. if raised else 2.),),)


def eliminate(hz, paths):
    # Each child presents its own impedance in series with its connecting spring.
    s = 1j*tau*hz
    spring = 100/s

    def impedance(f, loss):
        return .001*(s+2*loss+(tau*f)**2/s)

    load = impedance(220, 2)
    ratios = []
    for path in paths:
        child = 0.
        chain = []
        for mode in reversed(path):
            child += impedance(*mode)
            ratio = spring/(spring+child)
            chain.insert(0, ratio)
            child *= ratio
        load += child
        ratios.extend(np.cumprod(chain))
    return np.array([1., *ratios])/load


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures/loading/bank.npy'
    require(sha256(path.read_bytes()).hexdigest() ==
            'cd929fefff8c5ac220b4a036d678e48b8b1f30b2166ab30787fa52767e3e6bcf',
            'Changed bank capture')
    rows = np.load(path)
    require(rows.shape == (6, 1540) and np.isfinite(rows).all() and
            (rows[:, :4] == rows[0, :4]).all(), 'Incomplete controls')
    return rows[0, :4], rows[:, 4:].reshape(2, 3, 1536)


def relative(signal, target):
    return np.linalg.norm(signal-target)/np.linalg.norm(target)
