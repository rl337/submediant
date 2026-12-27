"""Synthetic flexural volume changes with a separate orifice solve."""
import json
from pathlib import Path
from itertools import product

import numpy as np
from scipy.optimize import brentq

from submediant.reed_motion import BladeFlow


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


OBSERVATIONS = {'blade_geometry': ('cases', 'area_error', 'gap_error', 'residual', 'piston')}


class BladeflowActions:
    def __init__(self, observer: BladeFlow):
        self.observer = observer

    def blade_geometry(self):
        flows = json.loads((Path(__file__).parents[1]/'fixtures/bladeflow/flows.json').read_text())
        area, rest, error, piston = [], [], [], []
        for q, (length, gap, drop, motion, speed, net) in zip(flows, pairs(), strict=True):
            np.testing.assert_allclose(q, net, atol=1e-16, rtol=0.)
            fit = self.observer.estimate(motion, speed, np.full_like(speed, drop), q,
                                         width_m=.01, density=1.2)
            area.append(abs(fit.swept_m2/(.01*length*3/8)-1))
            rest.append(abs(fit.rest_m/gap-1))
            error.append(fit.residual_m3_s)
            rigid = .01*(gap+motion)*np.sqrt(drop/.6)-.01*length*speed
            piston.append(np.sqrt(np.mean((q-rigid)**2)))
        return dict(cases=len(area), area_error=max(area), gap_error=max(rest),
                    residual=max(error), piston=min(piston))
