"""Observe strikes, grip, imposed pedal motion and contact resolution separately."""
from hashlib import sha256
from itertools import product
import json
from math import sqrt
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.cymbal_motion import (AnnularContact, NormalImpact, PressureDecay,
                                       RadialGrip, RimSeat)
from submediant.felt_contact import FeltLaw


def capture(name, digest):
    data = (Path(__file__).resolve().parents[1]/'fixtures/cymbals'/name).read_bytes()
    require(sha256(data).hexdigest() == digest, 'Changed cymbal target')
    return data


def targets():
    return json.loads(capture('control.json',
                              '42afdbf8ab13eb63aa1dc0759ef1ddbcdf66d82bb967e441ccab35ef6c83606b'))


def relative(actual, expected):
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


def collisions(impact):
    laws = [(FeltLaw(.05, 2e8, 1.5), .6),
            (FeltLaw(.6e-6, 4/3*3.5e9*sqrt(17.8e-6), 1.5), .05),
            (FeltLaw(.01, 1e9, 2.5, 40e-6), 1.)]
    rows = []
    for (law, speed), (impulse, peak, duration) in zip(laws, targets()['hits'], strict=True):
        for factor in (2, 8, 32, 128):
            rate = 48000*factor
            result = impact.resolve(law, speed, rate, rate//100)
            rows.append((abs(result.impulse_ns/impulse-1), abs(result.peak_n/peak-1),
                         abs(result.duration_s-duration)*rate, result.minimum_n))
    return np.asarray(rows).reshape(3, 4, 4)


OBSERVATIONS = {
    'sweep_grip': ('cases', 'error', 'loss_span', 'fixed_error', 'energy'),
    'tilt_rims': ('arc_error', 'impulse_error', 'wobble', 'dry_arc', 'squeeze'),
    'resolve_impacts': ('laws', 'impulse', 'peak', 'duration', 'minimum', 'coarse'),
    'pressure_choke': ('pressures', 'modal', 'wash', 'shared'),
}


class CymbalsActions:
    def __init__(self, grip: RadialGrip, rim: AnnularContact, impact: NormalImpact,
                 choke: PressureDecay):
        self.grip, self.rim, self.impact, self.choke = grip, rim, impact, choke

    def sweep_grip(self):
        path = .2+.65*(np.arange(3840)+.5)/3840
        loss = np.arange(2, 6)
        cases = product((.18, .55, .9), (.01, .04, .08, .06))
        rows = []
        for (r, w), goal in zip(cases, targets()['grips'], strict=True):
            start, end = self.grip.response(r, w, loss, path, 40., 48000)
            natural = start*np.exp(-loss*.08)
            fixed = natural*np.linalg.norm(end)/np.linalg.norm(natural)
            spread = np.ptp(np.log(abs(end/natural))/.08)
            rows.append((abs(np.column_stack((start, end))-goal).max(), spread,
                         relative(fixed, end), abs((fixed@fixed)/(end@end)-1)))
        error, span, diff, mismatch = zip(*rows)
        return dict(cases=len(rows), error=max(error), loss_span=min(span),
                    fixed_error=min(diff), energy=max(mismatch))

    def tilt_rims(self):
        data = capture('arc.f64', 'e4b60d3720965f2950dad5bef938e794a39edfa088a4d2a93f57a1e2bab405ff')
        time = (np.arange(960)+.5)/48000
        speed = np.where(time < .01, .13, -.13)
        gap = abs(time-.01)*.13-.0003
        arcs, impulses = [], []
        for wobble, air in ((1, 1), (1, 0), (0, 1)):
            tilt = .00045+wobble*.00022*np.sin(80*np.pi*time)
            arc, force = self.rim.sweep(RimSeat(12000., 4.*air, .0002), gap, tilt, speed, 1024)
            arcs.append(arc)
            impulses.append(force[480:].sum()/48000)
        expected = np.frombuffer(data, '<f8').reshape(3, -1)
        return dict(arc_error=abs(arcs-expected).max(),
                    impulse_error=max(abs(np.array(impulses)/targets()['release']-1)),
                    wobble=max(abs(arcs[0]-arcs[2])), dry_arc=max(abs(arcs[0]-arcs[1])),
                    squeeze=abs(impulses[1]/impulses[0]-1))

    def resolve_impacts(self):
        rows = collisions(self.impact)
        impulse, peak, duration, _ = rows[:, -1].T
        return dict(laws=len(rows), impulse=max(impulse), peak=max(peak), duration=max(duration),
                    minimum=rows[:, :, 3].min(), coarse=rows[:, 0, 1].max())

    def pressure_choke(self):
        data = capture('strike.f32', '3c1ac18c4c51f34714eb6b3cdad3b9e411016717f5c3a64fda85ff99d2a4c045')
        traces = np.frombuffer(data, '<f4').astype(float).reshape(5, 256, 2)
        errors = []
        for pressure, target in zip((.2, .5, .9, .76), traces[1:], strict=True):
            control = np.zeros(256)
            control[128:160] = pressure
            gains = self.choke.envelopes(control)
            actual = gains*traces[0]
            errors.append([relative(actual[128:, i], target[128:, i]) for i in range(2)])
        shared = relative(gains[128:, 0]*traces[0, 128:, 1], target[128:, 1])
        modal, wash = zip(*errors)
        return dict(pressures=len(errors), modal=max(modal), wash=max(wash), shared=shared)
