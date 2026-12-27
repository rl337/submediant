"""Independent angular and synchronized strike controls."""
from itertools import product

import numpy as np
from submediant.array_ports import AngularField, StrikePower


def sector(axis):
    phi = (1+np.sqrt(5))/2
    points = list(product((-1., 1.), repeat=3))
    for a, b in product((-1., 1.), repeat=2):
        for r in range(3):
            points.extend((np.roll((0., a, b*phi), r), np.roll((0., a*phi, b/phi), r)))
    directions = points/np.linalg.norm(points, axis=1, keepdims=True)
    x, y, z = directions.T
    pressure = 1+.4*x-.35*z+.2*x*y + 1j*(.1+.5*y-.6*z*z+.2*x*z)
    test = directions[:, axis] > .4
    return directions, pressure, test


def strike(frame):
    ratios = {100: (.5, .25, .75), 250: (.3, .6, .9)}[frame]
    signals = np.zeros((4, 2000))
    signals[0, frame] = 5.
    for i, ratio in enumerate(ratios, 1):
        delay = i*50
        wave = np.sin(2*np.pi*np.arange(500-delay)/50)
        for shift, gain in ((0, 1.), (1000, ratio)):
            start = frame+delay+shift
            signals[i, start:start+len(wave)] = gain*wave
    signals[1] = 50000*np.diff(signals[1], prepend=0.)
    return signals, 20*np.log10(ratios)


OBSERVATIONS = {'angular_sector': ('held', 'relative', 'constant'),
                'window_ratios': ('landmark', 'error_db', 'proxy_db')}


class ArrayportsActions:
    def __init__(self, field: AngularField, powers: StrikePower):
        self.field, self.powers = field, powers

    def angular_sector(self, axis: int):
        points, p, test = sector(axis)
        fit = self.field.predict(points[~test], p[~test], points[test])
        scale = np.linalg.norm(p[test])
        return dict(held=int(test.sum()), relative=np.linalg.norm(fit-p[test])/scale,
                    constant=np.linalg.norm(p[test]-p[~test].mean())/scale)

    def window_ratios(self, frame: int):
        signals, truth = strike(frame)
        result = self.powers.measure(*signals, 50000, 500, 1000)
        ratios = np.array([result.velocity_db, result.left_db, result.right_db])
        return dict(landmark=result.frame, error_db=max(abs(ratios-truth)),
                    proxy_db=min(abs(truth[1:]-truth[0])))
