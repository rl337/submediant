"""Synthetic flexural volume changes with a separate orifice solve."""
from itertools import product

import numpy as np
from scipy.optimize import brentq


def pairs():
    x, weights = np.polynomial.legendre.leggauss(8)
    x = (x+1)/2
    phase = np.arange(64)*np.pi/32
    motion = .00012*np.sin(phase)
    speed = .00012*400*np.pi*np.cos(phase)
    for span, gap, drop in product((.016, .021), (.00035, .00055), (300., 900.)):
        swept = .005*span*(weights@(x*x*(3-x)/2))
        slit = np.array([brentq(lambda q: .6*(q/(.01*h))**2-drop, 0., .01, xtol=1e-18)
                         for h in gap+motion])
        yield span, gap, drop, motion, speed, slit-speed*swept
