"""Compare native motion against spatial solves, frozen NESS samples and static loads."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.bow_spatial import BowLoop, ModalGrid, MovingStop, PinnedPair, StickCrossing
from submediant.component_model import require
from submediant.luthier_ribbon import FlexibleRibbon


def capture(name):
    path = Path(__file__).resolve().parents[1]/'fixtures/spatial/observations.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            'b2ef461764bcf9de765c63c996115c161dca40b3d16a3b00eaf771d96ada8153', 'Changed spatial controls')
    with np.load(path) as targets:
        return targets[name]


def relative(actual, expected):
    require(actual.shape == expected.shape and np.isfinite(actual).all() and np.linalg.norm(expected) > 0,
            'Invalid motion trace')
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


OBSERVATIONS = {
    'slide_stop': ('wire', 'receiver', 'finger', 'parked', 'disconnected'),
    'grid_response': ('normal', 'friction', 'pressure', 'shear', 'linear', 'vented'),
    'cross_pair': ('transitions', 'shift', 'minimum', 'static', 'residual', 'refinement'),
    'segment_pitch': ('cents', 'floor', 'unaffected')
}


class SpatialActions:
    def __init__(self, stop: MovingStop, loop: BowLoop, crossing: StickCrossing,
                 ribbon: FlexibleRibbon, grid: ModalGrid):
        self.stop, self.loop, self.crossing, self.ribbon, self.grid = stop, loop, crossing, ribbon, grid

    def slide_stop(self):
        def trace(end, spring):
            pair = PinnedPair(.65, 70, 7850*np.pi*.0003**2, 2e11*np.pi*.0003**4/4, .75, spring)
            return self.stop.pair(pair, .005, 20000., 24000., np.linspace(.32, end, 384, endpoint=False),
                                  np.ones(384))

        targets = capture('network')
        traces = [trace(end, 500.) for end in (.32, .56, .18)]
        errors = [[relative(a, b) for a, b in zip(row.T, ref.T, strict=True)]
                  for row, ref in zip(traces, targets, strict=True)]
        wire, receiver, finger = np.max(errors, axis=0)
        return dict(wire=wire, receiver=receiver, finger=finger,
                    parked=min(relative(traces[0][:, 0], ref[:, 0]) for ref in targets[1:]),
                    disconnected=abs(trace(.18, 0.)[:, 1]).max())

    def grid_response(self):
        normal = .35*np.minimum(1., np.arange(1, 513)/60)
        def bow(mu):
            return self.grid.bow(31, 7, 19, .4, .0001, 48000., normal, .2, .1, mu)
        x, y = capture('wire').T
        a, b = bow(.3).T
        rows = []
        for speed, ref in zip((1., 2.), capture('plate'), strict=True):
            def run(stretch, air):
                return self.grid.plate(9, (4, 4), (2, 4), speed, 48000., 512, .001, stretch, air)
            rows.append((relative(run(1e4, .012), ref), relative(run(0., .012), ref),
                         relative(run(1e4, 0.), ref)))
        exact, linear, vented = zip(*rows)
        return dict(normal=relative(a, x), friction=relative(b, y), pressure=max(exact),
                    shear=relative(bow(0.)[:, 1], y), linear=min(linear), vented=min(vented))

    def cross_pair(self):
        rows = []
        for period in (600, 400):
            gaps = np.r_[.0015*np.sin(2*np.pi*np.arange(period)/period), np.zeros(120)]
            static = np.array([self.ribbon.distribute(1., [g,-g], [4000.,4000.]) for g in gaps])
            low, high = [self.crossing.sweep(1., 4000., .005, .8, 24000., gaps, n) for n in (2, 4)]
            changes = [np.flatnonzero(np.diff(line > 0))+1 for line in high.T]
            shifts = []
            for events, line in zip(changes, static.T):
                require(len(events) >= 2 and high[0].min() > 0, 'Missing lift or recontact')
                shifts.extend(abs(events[:2]-(np.flatnonzero(np.diff(line > 0))+1)))
            rows.append((min(map(len, changes)), max(shifts), high.min(), abs(static.sum(1)-1).max(),
                         np.sqrt(np.mean((high[period:].sum(1)-1)**2)), relative(low, high)))
        transitions, shifts, minimum, static, residual, refinement = zip(*rows)
        return dict(transitions=min(transitions), shift=int(min(shifts)), minimum=min(minimum),
                    static=max(static), residual=min(residual), refinement=max(refinement))

    def segment_pitch(self):
        f = np.array([[[self.loop.pitch(48000., hz, p, 4., m, .6) for m in (0., 2.)]
                       for p in (.003, .024, .127)] for hz in (200., 600.)])
        shift = 1200*np.log2(f[:, :, 0]/f[:, :, 1])
        return dict(cents=abs(1200*np.log2(f/capture('pitch'))).max(),
                    floor=shift[:, 0].min(), unaffected=abs(shift[:, -1]).max())
