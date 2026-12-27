"""Independent vent determinant and external upstream pressure observations."""
from hashlib import sha256
import json
from pathlib import Path
from math import pi, sin, cos, tau

import numpy as np
from scipy.optimize import brentq

from submediant.apex_motion import ApexBore, ApexModes, ParallelReed, ReedJunction
from submediant.component_model import require


def taps(pressure):
    windows = np.asarray(pressure).reshape(4, 3840)
    probe = np.exp(-1j*tau*np.outer([440, 880, 1320], np.arange(3840))/96000)
    harmonics = windows @ probe.T/3840
    return np.column_stack((np.sqrt(np.mean(windows**2, axis=1)), harmonics.real, harmonics.imag))


def reference(distance, lumped):
    # Unknowns are the amplitudes at the two pressure nodes and vent flow.
    # Left wave starts at the apex, or the matched low frequency termination.
    def determinant(hz):
        k = tau*hz/343
        left = k*distance
        right = k*(.52-distance)
        if lumped:
            p = sin(left)+.08*k*cos(left)
            flow = cos(left)-.08*k*sin(left)
        else:
            p, flow = sin(left+.08*k), cos(left+.08*k)
        return np.linalg.det([[p, -sin(right), 0.], [flow, cos(right), 1.],
                              [p, 0., -k*1.2]])
    return np.array([brentq(determinant, n*343/1.2-40, n*343/1.2+120)
                     for n in range(1, 5)])


OBSERVATIONS = {
    'apex_vent': ('poles_hz', 'fourth_hz', 'node_hz', 'shift_hz', 'low'),
    'apex_pressure': ('base', 'reserve', 'unchanged'),
}


class ApicesActions:
    def __init__(self, modes: ApexModes, reed: ParallelReed):
        self.modes, self.reed = modes, reed

    def apex_vent(self):
        errors, differences, second = [], [], []
        for position in (.18, .22, .26):
            path = ApexBore(.52, .08, position, 1.2, 343.)
            fourth = []
            for lumped in (False, True):
                actual = [self.modes.pole(path, n*343/1.2-40, n*343/1.2+120, lumped=lumped)
                          for n in range(1, 5)]
                errors.append(max(abs(actual-reference(position, lumped))))
                fourth.append(actual[3])
                if not lumped:
                    second.append(actual[1])
            differences.append(abs(fourth[0]-fourth[1]))
        low = [np.tan(self.modes.phase(.08, tau/343, lumped=flag)) for flag in (False, True)]
        return dict(poles_hz=max(errors), fourth_hz=min(differences),
                    node_hz=abs(second[1]-343/.6),
                    shift_hz=min(abs(np.subtract(second[::2], second[1]))),
                    low=abs(low[0]/low[1]-1))

    def apex_pressure(self):
        raw = (Path(__file__).parents[1]/'fixtures/apices/apex_pressure.json').read_bytes()
        require(sha256(raw).hexdigest() ==
                'cf0df32c666ec6fcea478b4dade1749c7855ee5ab3aa5ed71b56ccb2faa49d11',
                'Changed oboe observations')
        base, reserve = np.array(json.loads(raw))
        t = np.arange(15360)/96000
        ramp = .5-.5*np.cos(pi*np.minimum(1., t/.012))
        mouth = .6*ramp*(1+13/36*np.exp(-t/.04))
        x = np.clip((t-.008)/.003, 0., 1.)
        aperture = .8*x*x*(3-2*x)

        def render(length):
            neck = ReedJunction(440., 4., length, 343., 572., 2775., 30., 9000., .975, .997)
            return taps(self.reed.pressure(neck, mouth, aperture, 96000))

        def error(candidate, target):
            return np.linalg.norm(candidate-target, axis=1)/np.linalg.norm(target, axis=1)

        normal = render(.08)
        return dict(base=max(error(normal, base)), reserve=max(error(render(.06), reserve)),
                    unchanged=min(error(normal, reserve)))
