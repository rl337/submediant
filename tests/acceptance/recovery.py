"""Reversal and thermal controls on prescribed bow motion."""
from math import exp, pi

import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.optimize import bisect

from submediant.bow_recovery import BowFriction, LayerCooling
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


OBSERVATIONS = {
    'reverse_slip': ('cases', 'wrong_branch', 'failures', 'residual', 'speed_error',
                     'iterations', 'cap_reported', 'raw_residual', 'raw_failures'),
    'cool_layer': ('rests', 'work_change', 'heat_change', 'force_error', 'frame_error',
                   'force_ratio', 'frame_ratio'),
}


class RecoveryActions:
    def __init__(self, friction: BowFriction, cooling: LayerCooling, bows: BowSessions):
        self.friction, self.cooling, self.bows = friction, cooling, bows

    def reverse_slip(self):
        rows = []
        last_gain = None
        previous = 0.
        for gain, drive, target, raw, failed in reversals():
            if gain != last_gain:
                previous = 0.
            last_gain = gain
            result = self.friction.solve(drive, gain, 100., previous)
            previous = result.velocity_m_s
            rows.append((np.sign(previous) != np.sign(target), not result.converged,
                         abs(residual(previous, gain, drive)), abs(previous-target),
                         result.iterations, raw, failed))
        sign, failed, errors, speed, steps, raw, missed = zip(*rows)
        short = self.friction.solve(.2, 2.1, 100., -.2, max_steps=1)
        return dict(cases=len(rows), wrong_branch=sum(sign), failures=sum(failed),
                    residual=max(errors), speed_error=max(speed), iterations=max(steps),
                    cap_reported=int(not short.converged), raw_residual=max(raw),
                    raw_failures=sum(missed))

    def cool_layer(self, *, rests_ms: list):
        rests = np.asarray(rests_ms)*.001
        model = self.bows.contact(BowSurface(), False)
        work, hot, target, baseline = reference(model, rests)
        other = self.bows.contact(BowSurface(), False)
        actual_work, initial = warm(other)
        predicted = [restart(other, initial*self.cooling.retain(t, other.surface.cooling_s, 64))
                     for t in rests]
        errors = abs(predicted-target)
        ratios = np.linalg.norm(errors, axis=0)/np.linalg.norm(baseline-target, axis=0)
        return dict(rests=len(rests), work_change=abs(work-actual_work), heat_change=abs(hot-initial),
                    force_error=max(errors[:, 0]), frame_error=max(errors[:, 1]),
                    force_ratio=ratios[0], frame_ratio=ratios[1])
