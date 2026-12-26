"""Measure isolated reflected waves, branch loading and pressure regimes."""

import numpy as np

FREQUENCIES = np.arange(400, 2101)/20
OPENINGS = (0., .01, .02, .04, .08, .125, .25, .5, .75, 1.)


def moments(ports):
    return [value for block in (ports[:864], ports[864:]) for port in block.T
            for value in (port.sum(), port@port, abs(port).max())]


def resonances(response, previous):
    level = abs(response)
    low = np.argmax(level[:601])
    peaks = np.where((level[1:-1] > level[:-2]) & (level[1:-1] > level[2:]))[0]+1
    top = min((i for i in peaks if i > 1100), key=lambda i: abs(previous-FREQUENCIES[i]))
    loudest = 1100+np.argmax(level[1100:])
    return FREQUENCIES[low], level[low], FREQUENCIES[top], level[top], FREQUENCIES[loudest]


def track(responses):
    previous = 90.
    rows = []
    for response in responses:
        rows.append(resonances(response, previous))
        previous = rows[-1][2]
    return rows


def dominant(wave):
    tail = wave[-8192:]
    if not np.isfinite(tail).all() or tail.std() < 1e-9:
        raise ValueError('No finite signal')
    power = abs(np.fft.rfft(np.hanning(len(tail))*(tail-tail.mean()), 65536))
    return (28+np.argmax(power[28:410]))*48000/65536
