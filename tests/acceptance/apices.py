"""Independent vent determinant and external upstream pressure observations."""
from math import pi, sin, cos, tau

import numpy as np
from scipy.optimize import brentq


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
