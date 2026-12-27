"""Analytic chirps and independent direct least squares on development data."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import numpy as np


def development():
    raw = (Path(__file__).parents[1]/'fixtures/jettiming/prefixes.json').read_bytes()
    if sha256(raw).hexdigest() != '99461320026561b50b0764686ab84f225733ece0fc2744fd33ad89488aa5b04b':
        raise ValueError('Changed jet timing controls')
    return np.asarray(json.loads(raw)).transpose(0, 2, 1)


def chirps():
    for slope, phase, lag in product((-2., 2.), (.4, 1.2), (3, 9, 15)):
        def wave(t):
            return np.cos(phase+2*np.pi/48000*(1310*t+slope/2*(t-127.5)**2))
        ticks = np.arange(288)
        yield wave(ticks), .3*wave(ticks-lag), lag, slope


def fit(x, hz):
    phase = 2*np.pi*hz*np.arange(len(x))/48000
    basis = np.stack([np.cos(phase), np.sin(phase)], axis=1)
    terms = np.linalg.lstsq(basis, x, rcond=None)[0]
    return np.linalg.norm(x-basis@terms), complex(terms[0], -terms[1])


def lead(x, y, hz=1310):
    return np.angle(fit(y, hz)[1]*fit(x, hz)[1].conjugate())


def reference(x, y):
    def coefficient(offset):
        section = y[offset:offset+256]
        return sum(section*x[:256])/np.sqrt(sum(section**2)*sum(x[:256]**2))

    lag = max(range(33), key=coefficient)
    aligned = y[lag:lag+256]
    halves = []
    for start in (0, 128):
        a, b = x[start:start+128], aligned[start:start+128]
        hz = min(range(910, 1711, 10), key=lambda h: fit(b, h)[0])
        halves.append((hz, lead(a, b, hz), lead(a, b)))
    return lag, coefficient(lag), lead(x, y), lead(x[:256], y[:256]), lead(x[:256], aligned), halves
