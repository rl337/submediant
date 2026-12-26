"""Matched contact spectra, force balance and direct plucked-loop observations."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.pluck_transfer import ContactPatch, MovingString, PickEquilibrium, PluckResponse, PoleFlux


def relative(x, y):
    require(np.linalg.norm(y) > 0, 'Silent target')
    return float(np.linalg.norm(x-y)/np.linalg.norm(y))


def loop_errors(candidate, host, offset):
    return relative(candidate, host), relative(candidate[offset:], host[offset:])


def contact_errors(candidate, target, known, recovered):
    return relative(candidate[known], target[known]), relative(candidate[recovered], target[recovered])


def load_errors(rows, reference):
    difference = np.max(abs(np.asarray(rows)-reference), axis=0)
    return float(difference[0]), float(max(difference[1:5])), float(difference[5])


def capture(name, digest):
    data = (Path(__file__).resolve().parents[1]/'fixtures/transfers'/name).read_bytes()
    require(sha256(data).hexdigest() == digest, 'Changed pluck capture')
    return data


def targets():
    return json.loads(capture('targets.json', 'd36e89d9076049a06811ba6f76fd696124090b11638d8f634fd06f64bd157a4f'))


OBSERVATIONS = {
    'move_contact': ('missing', 'unresolved', 'held', 'nodes', 'double'),
    'load_string': ('cases', 'force', 'motion', 'flux', 'reversals', 'spring',
                    'tension', 'clearance', 'invariant'),
    'move_anjok': ('settings', 'full', 'tail', 'fixed', 'rms'),
}


class TransfersActions:
    def __init__(self, response: PluckResponse, pick: PickEquilibrium, pole: PoleFlux, loop: MovingString):
        self.response, self.pick, self.pole, self.loop = response, pick, pole, loop

    def move_contact(self, *, floor: float):
        rows = targets()[0]
        patches = [ContactPatch(x, w) for x, w, _ in rows]
        y = np.array([row[2] for row in rows])
        one = self.response.recover(patches[:1], y[:1], floor)
        both = self.response.recover(patches[:2], y[:2], floor)
        nodes = np.arange(1, 25) % 4 == 0
        known = np.arange(1, 25) != 20
        weights = patches[2].weights(24)
        held, error = contact_errors(np.nan_to_num(both)*weights, y[2], known, nodes & known)
        return dict(missing=bool(np.array_equal(np.isnan(one), nodes)),
                    unresolved=bool(np.array_equal(np.isnan(both), ~known)),
                    held=held, nodes=error, double=relative((y[0]*weights)[known], y[2, known]))

    def load_string(self, *, stroke_m: float):
        measured = targets()[1]
        rows = []
        for k, t, g, s, *_ in measured:
            load = self.pick.solve(stroke_m, (.8, .6), k, .64, t, .0008, s)
            flux = self.pole.change(.002, .01, g, load.string_m[0])
            rows.append([load.force_n, *load.string_m, *load.support_m, flux])
        force, motion, flux = load_errors(rows, np.array(measured)[:, 4:])
        grid = np.array(rows).reshape(2, 2, 2, 2, 6)
        return dict(cases=len(rows), force=force, motion=motion, flux=flux,
                    reversals=int(np.sum(np.prod(grid[..., 4], axis=3) < 0)),
                    spring=float(abs(np.diff(grid[..., 0], axis=0)).min()),
                    tension=float(abs(np.diff(grid[..., 0], axis=1)).min()),
                    clearance=float(abs(np.diff(grid[..., 5], axis=2)).min()),
                    invariant=bool((np.diff(grid[..., :5], axis=2) == 0).all()))

    def move_anjok(self, *, positions: list):
        data = capture('string.f32', '199968ebb6ab979e4bd4f317dc52da12f0c027081d1c64f0f21e1f71d4d0fd01')
        clips = np.frombuffer(data, '<f4').astype(float).reshape(3, 8192)
        excitation = np.maximum(0., .5-abs(np.arange(8192)/128-.5))
        errors, fixed = [], []
        for position, host in zip(positions, clips[1:], strict=True):
            target = np.full(8192, 44100/220)
            target[1024:] = 44100*position/132
            candidate = self.loop.render(excitation, target, .001, 1/3, .999, .9995)
            errors.append(loop_errors(candidate, host, 1024))
            fixed.append(loop_errors(clips[0], host, 1024)[1])
        return dict(settings=len(errors), full=max(v[0] for v in errors),
                    tail=max(v[1] for v in errors), fixed=min(fixed),
                    rms=float(np.sqrt(np.mean(clips**2, axis=1)).min()))
