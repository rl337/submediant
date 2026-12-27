"""Reversal and thermal controls on prescribed bow motion."""
from math import exp, pi

import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.optimize import bisect

from submediant.component_model import RATE, require
from submediant.luthier_equipment import BowSurface, SurfaceState
from .bow import BowSessions


def residual(q, gain, drive):
    return q*(1+gain*exp(-100*q*q))-drive


def reversals():
    sweep = np.linspace(-.4, .4, 41)
    for gain in (.012, 1., 2.1):
        previous = 0.
        for drive in [*sweep, *sweep[-2::-1], .2, -.2]:
            target = bisect(residual, -.5, .5, args=(gain, drive), xtol=1e-14)
            q = previous
            for _ in range(32):
                slope = 1+gain*(1-200*q*q)*exp(-100*q*q)
                update = residual(q, gain, drive)/slope
                q -= update
                if abs(update) <= 1e-4:
                    break
            yield gain, drive, target, abs(residual(q, gain, drive)), abs(update) > 1e-4
            previous = q


def slab(cells, times, slow_s):
    # Zero flux at the first face and antisymmetric ghost at the ambient face.
    diag = np.full(cells, 2.)
    diag[0], diag[-1] = 1., 3.
    rates, shapes = eigh_tridiagonal(diag, -np.ones(cells-1))
    rates *= (2*cells/pi)**2/slow_s
    return np.exp(-np.outer(times, rates)) @ (shapes.sum(axis=0)**2/cells)


def warm(model):
    state = SurfaceState((), None, np.empty((0, 2)))
    work = sum(model.advance(state, 1., .8)*.8/RATE for _ in range(round(.12*RATE)))
    return work, state.temperature


def restart(model, heat):
    state = SurfaceState((), None, np.empty((0, 2)), temperature=heat)
    for frame in range(1, 1001):
        cap = .25+.45/(1+state.temperature*model.cooling)
        magnitude = -model.advance(state, 1., -.061)
        if magnitude == cap:
            return magnitude, frame
    raise AssertionError('No slip after lift')


def reference(model, rests):
    work, hot = warm(model)
    def probe(cells):
        heat = hot*slab(cells, rests, model.surface.cooling_s)
        return heat, np.array([restart(model, h) for h in heat])
    coarse, low = probe(256)
    heat, target = probe(512)
    require(max(abs(coarse-heat)) < 1e-4 and max(abs(low[:, 1]-target[:, 1])) <= 1,
            'Unresolved spatial control')
    base = []
    for duration in rests:
        state = SurfaceState((), None, np.empty((0, 2)), temperature=hot)
        for _ in range(round(duration*RATE)):
            model.advance(state, 0., 0.)
        base.append(restart(model, state.temperature))
    return work, hot, target, np.array(base)
