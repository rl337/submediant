"""Calibration and reserved pairs with independent timing and pitch truth."""
from itertools import product

import numpy as np


def controls(seeds):
    t = np.arange(288)
    for seed, slope, delay in product(seeds, (-1.5, 1.5), (4, 13, 26)):
        rng = np.random.default_rng([seed, int(slope > 0), delay])
        phase = rng.uniform(0., 2*np.pi)
        for role in ('clear', 'weak', 'periodic', 'double', 'edge', 'outside'):
            lag = {'periodic': 1, 'edge': 32 if slope > 0 else 0}.get(role, delay)
            center = 1850 if role == 'outside' else 1310

            def signal(n):
                a = 2*np.pi*n/48000
                if role == 'periodic':
                    return np.cos(phase+1600*a)
                if role == 'double':
                    return np.cos(phase+1125*a)+np.cos(phase+1500*a)
                return np.cos(phase+center*a+np.pi*slope*(n-127.5)**2/48000)

            x = signal(t)+rng.normal(0., .04, len(t))
            noise = 2. if role == 'weak' else .04
            y = .3*(signal(t-lag)+rng.normal(0., noise, len(t)))
            yield role, x, y, lag, (center-64*slope, center+64*slope)


def reserved():
    return controls((7, 13, 19))


def snapshot(reading):
    return [reading.frames, round(reading.correlation, 9), *reading.carrier_hz]
