"""Independent integrated cycles, characteristic roots and impulse responses."""
from dataclasses import replace
from math import exp, log, tau

import numpy as np
from scipy.signal import lfilter

from submediant.air_supply import WindChest
from .supply import _pair, _pole, _reference


def chanter_target(rate, frames, phase):
    t = np.arange(1, frames+rate//25+1)/rate
    cut = np.minimum(t, frames/rate)
    angle = phase+tau*(440*t+110*cut)
    envelope = 1-(1-np.exp(-cut/.008))*np.exp(-(t-cut)/.008)
    return envelope*np.exp(1j*angle)


def bellows():
    pair = _pair(50.)
    return (pair, replace(pair, blow_hz=283., draw_hz=340.)), WindChest(
        1400., 1e-7, 6e-8, 1.5e-6, 3e-6, .0002)


def reference_ranks():
    pairs, chest = bellows()
    loaded = 1400+_reference(chest, .0003, .002)[120]
    for sign in (1, -1):
        starts = [next(p for p in range(10, 1401, 10)
                       if _pole(pair, sign*p, 1., True)[0] > 0) for pair in pairs]
        beats = [abs(np.diff([_pole(pair, sign*p, 1., True)[1] for pair in pairs])[0])
                 for p in (1400, loaded)]
        yield starts, beats


# Jet transit, reed, valve, drone, oral/nasal. Delays in samples.
PATHS = (((7, .56),), ((14, -.68),), ((9, .38), (17, .35)),
         ((31, .88),), ((11, -.32), (16, .45)))


def response(paths, drive):
    denominator = np.zeros(max(d for d, _ in paths)+1)
    denominator[0] = 1.
    for lag, gain in paths:
        denominator[lag] -= gain
    impulse = lfilter([1.], denominator, np.eye(1, len(drive))[0])
    return np.convolve(drive, impulse)[:len(drive)]
