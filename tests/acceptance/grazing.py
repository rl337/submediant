"""Check aligned displacement, work, feedback and steady branches."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.string_feedback import CubicFeedback, DoubleWell, GrazingSupport, SupportMode


def capture(name):
    path = Path(__file__).resolve().parents[1]/'fixtures/grazing/targets.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            '961bae208aa2a95bf340668829e37484da04edf8b11c84143fc366b5737fc2a4',
            'Changed feedback controls')
    with np.load(path) as source:
        return source[name]


def relative(trace, target):
    require(trace.shape == target.shape and np.isfinite(trace).all()
            and np.linalg.norm(target) > 0, 'Invalid feedback trace')
    return np.linalg.norm(trace-target)/np.linalg.norm(target)


def energy(x, speed):
    return .001*((2*np.pi*220*x)**2+speed**2)


def switches(x):
    return np.flatnonzero(np.diff(np.sign(x)))+1


OBSERVATIONS = {
    'head_decay': ('displacement', 'energy', 'ratio'),
    'bridge_graze': ('displacement', 'work', 'muted_j', 'minimum_j', 'match', 'contrast'),
    'cubic_band': ('oscillator', 'filtered', 'wrong_gain'),
    'well_switch': ('separation', 'outward', 'fold', 'index_error', 'state', 'peak'),
}


class GrazingActions:
    def __init__(self, support: GrazingSupport, bank: CubicFeedback, well: DoubleWell):
        self.support, self.bank, self.well = support, bank, well

    def head_decay(self):
        traces, energies, levels = [], [], []
        for hz, target in zip((0, 170, 220, 280), capture('heads'), strict=True):
            tension = .3*(2*np.pi*.16*hz/2.404825557695773)**2
            head = SupportMode.circular(.16, .3, tension, .004, 25.) if hz else None
            response = self.support.ring(SupportMode(.002, 220, 1.), head, 180., 0., 0., .7, 24000, 3600)
            traces.append(relative(response.donor_m, target[:-1]))
            levels.append(energy(response.donor_m[-1], response.final_speed_m_s))
            energies.append(abs(levels[-1]/energy(*target[-2:])-1))
        return dict(displacement=max(traces), energy=max(energies),
                    ratio=levels[2]/min(levels[0], levels[1], levels[3]))

    def bridge_graze(self):
        targets = capture('contacts')
        responses, errors = [], []
        for (k, hz), target in zip(((0, 0), (1400, 0), (1400, 220), (1400, 440)), targets, strict=True):
            receiver = SupportMode(.002, hz, 2.) if hz else None
            result = self.support.ring(SupportMode(.002, 220, 1.), receiver, 50. if hz else 0.,
                                       k, .00018, .7, 24000, 1200)
            errors.append(relative(result.donor_m, target[:-1]))
            responses.append(result)

        def observe(x):
            return x-1400*np.maximum(0, x-.00018)/(.002*(2*np.pi*220)**2)

        overlay, closed = [observe(r.donor_m) for r in responses[:2]]
        overlay *= np.linalg.norm(closed)/np.linalg.norm(overlay)
        work = np.array([r.positive_return_j for r in responses])
        return dict(displacement=max(errors), work=max(abs(work[2:]/targets[2:, -1]-1)),
                    muted_j=max(abs(work[:2])), minimum_j=min(work[2:]),
                    match=abs(np.linalg.norm(closed)/np.linalg.norm(overlay)-1),
                    contrast=relative(overlay, closed))

    def cubic_band(self):
        drive = np.zeros(256)
        drive[::34], drive[17::34] = .35, -.35
        targets = capture('bank')
        traces = [self.bank.response(drive, 12000, 48000, 1., gain, .25, 3.) for gain in (.5, 1.5, 1.1)]
        errors = [[relative(x, y) for x, y in zip(actual.T, target.T, strict=True)]
                  for actual, target in zip(traces, targets, strict=True)]
        return dict(oscillator=max(e[0] for e in errors), filtered=max(e[1] for e in errors),
                    wrong_gain=relative(traces[0][:, 1], targets[-1, :, 1]))

    def well_switch(self):
        drive = np.r_[np.arange(-20, 21), np.arange(19, -21, -1)]/20
        spread, offset, indices, errors, peaks, turns = [], [], [], [], [], []
        for gain, target in zip((0., .5), capture('folds'), strict=True):
            for step in (.1, .05):
                trace, peak = self.well.settle(drive, gain, 2., 1., 50., step)
                events = switches(trace[:, 0])
                require(len(events) == 2, 'Expected two switching points')
                indices.append(max(abs(events-switches(target[:, 0]))))
                spread.append(trace[60, 0]-trace[20, 0])
                turns.append(abs(drive[events]))
                offset.append(max(abs(turns[-1]-2*((1+gain)/3)**1.5)))
                errors.append(abs(trace-target).max())
                peaks.append(peak)
        return dict(separation=min(spread), outward=np.min(np.subtract(turns[2:], turns[:2])),
                    fold=max(offset), index_error=max(indices), state=max(errors), peak=max(peaks))
