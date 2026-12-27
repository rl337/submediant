"""Contact, rotating palm, membrane and receiver observations."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.palm_motion import ContactPatch, GestureResponse, Palm, PalmDamping, VibratingGrid


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures/palms/reference.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            '5e3be53d1834000352d01abacee0b275dc358bf06e0c944e195e1f2d0189c5fd',
            'Changed hand-drum controls')
    with np.load(path) as rows:
        return {name: rows[name].astype(float) for name in rows.files}


def relative(actual, expected):
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


def shares(energy):
    return energy[..., 0]/energy.sum(axis=-1)


OBSERVATIONS = {
    'balance_corners': ('probes', 'read', 'power', 'force', 'inactive', 'omission', 'spread'),
    'strike_lattice': ('cases', 'motion', 'narrow', 'rounded'),
    'rotate_palm': ('energy', 'swing', 'diagonal', 'roundness', 'decay'),
    'cross_gestures': ('paths', 'dry', 'wet', 'force_contrast', 'filter_contrast', 'leak'),
}


class PalmsActions:
    def __init__(self, point: ContactPatch, grid: VibratingGrid,
                 hold: PalmDamping, gesture: GestureResponse):
        self.point, self.grid, self.hold, self.gesture = point, grid, hold, gesture

    def balance_corners(self):
        expected = capture()['probes']
        rows = []
        for i, probe in enumerate(expected[:-1]):
            count = 1+i//4
            weights = self.point.weights(.25, .75, tuple(k < count for k in range(4)))
            axial = np.eye(4)[i%4]
            velocity = self.point.sample(weights, axial)
            for sign in (-1., 1.):
                loads = self.point.distribute(weights, sign)
                rows.append((abs(velocity-probe[0]), abs(loads@axial-sign*velocity),
                             abs(sum(loads)-sign), sum(abs(loads[count:]))))
        read, power, force, inactive = np.max(rows, axis=0)
        return dict(probes=len(rows), read=read, power=power, force=force, inactive=inactive,
                    omission=max(abs(expected[:-1, 1]-1)), spread=expected[-1, 1])

    def strike_lattice(self):
        traces = capture()['traces']
        distances = np.array([[2.82, 2., 2.82], [2., 1., 2.], [2.82, 2., 2.82]])
        drive = np.zeros(128)
        drive[0] = 1.

        def strike(xy, kernel):
            return self.grid.strike((6, 7), xy, 8., .997, drive, kernel)

        wide, narrow = [], []
        for xy, expected in zip(((2., 2.), (2.25, 2.75), (3.6, 1.3)), traces, strict=True):
            wide.append(relative(strike(xy, 1/distances), expected))
            narrow.append(relative(strike(xy, [[1.]]), expected))
        rounded = relative(strike((4., 1.), 1/distances), traces[-1])
        return dict(cases=len(wide), motion=max(wide), narrow=min(narrow), rounded=rounded)

    def rotate_palm(self):
        omega = 2*np.pi*200
        energy, errors = [], []

        def envelope(state):
            return np.linalg.norm(np.r_[state[2:]+3*state[:2], np.sqrt(omega**2-9)*state[:2]])

        for angle in (0., np.pi/4, np.pi/2):
            for a, b in ((.04, .01), (.02, .02)):
                palm = Palm(a, b, angle, 1000.)
                state = self.hold.evolve([0., 0., 1., 1.], 200., 3., .1, .05, palm)
                energy.append(.5*((omega*state[:2])**2+state[2:]**2))
                end = self.hold.evolve(state, 200., 3., .1, .05, None)
                errors.append(abs(-np.log(envelope(end)/envelope(state))/.05-3))
        energy = np.array(energy).reshape(3, 2, 2)
        target = capture()['energy']
        share = shares(energy)
        return dict(energy=abs(energy.sum(axis=-1)/target.sum(axis=-1)-1).max(),
                    swing=abs(share[0, 0]-share[2, 0]), diagonal=abs(share[1, 0]-.5),
                    roundness=max(abs(share[:, 1]-.5)), decay=max(errors))

    def cross_gestures(self):
        target = capture()['outputs']
        dry, wet = [], []
        for n in (6, 48):
            drive = np.zeros(1024)
            drive[:n] = (1-np.cos(2*np.pi*(np.arange(n)+.5)/n))/n
            for taps in ((1.,), (.5, .5)):
                source, result = self.gesture.render((200., 3600.), 20., 24000, drive, taps)
                dry.append(source)
                wet.append(result)
        dry_error = max(relative(row, target[i//2, 0]) for i, row in enumerate(dry))
        wet_error = max(relative(row, target[i//2, i%2]) for i, row in enumerate(wet))
        return dict(paths=len(wet), dry=dry_error, wet=wet_error,
                    force_contrast=relative(dry[2], dry[0]), filter_contrast=relative(wet[1], wet[0]),
                    leak=max(np.max(abs(dry[i]-dry[i+1])) for i in (0, 2)))
