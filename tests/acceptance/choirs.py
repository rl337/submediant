"""Isolated voice checks and grouped FM engine measurements."""
from hashlib import sha256
import json
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from scipy.optimize import brentq


def projection(signal):
    blocks = signal.reshape(8, 64)
    basis = np.exp(-2j*pi*np.outer(np.arange(64), [1, 3, 5])/128)
    means = blocks @ basis/64
    return np.column_stack((np.sqrt(np.mean(blocks**2, axis=1)), means.real, means.imag))


def bursts(seed, variable_period, variable_gain, noisy):
    rng = np.random.default_rng(seed)
    sign = (-1)**np.arange(6)
    widths = 120+4*sign*variable_period
    gains = 1+.08*sign*variable_gain
    breath = .04*noisy
    half = np.sin(pi*(np.arange(30)+.5)/60)**2
    signal = []
    for duration, level in zip(widths, gains):
        delta = breath*rng.choice([-1, 1], 30)
        signal.extend(np.r_[level*half*(1+delta), (level*half*(1-delta))[::-1],
                            np.zeros(duration-60)])
    return signal, np.column_stack((widths, gains, np.full(6, breath)))


def resonance(length, area):
    # Unit upstream area, unit source pressure, rigid source and zero lip pressure.
    def lip_pressure(hz):
        phase = pi*hz*length/343
        return cos(phase)**2-sin(phase)**2/area
    return brentq(lip_pressure, 0, 343/(2*length))


def reference(length, area, fundamental, lower):
    target = fundamental*(2 if lower else 1.03)
    first = resonance(length, area)
    low, high = ((.8, 1.2) if lower else (1., 1.5))
    bounds = [resonance(length, area*x) for x in (low, high)]
    moved = target if bounds[0] <= target <= bounds[1] else (
        first if lower else np.clip(target, *bounds))
    return first, moved, target


SECTIONS = ((.178, (150, 190)), (.168, (165, 200)), (.155, (370, 440)), (.145, (410, 500)))
