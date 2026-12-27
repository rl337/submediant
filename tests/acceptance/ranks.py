"""External organ summaries and independent wind targets."""
import json
from hashlib import sha256
from math import cos, exp, pi, sin, sqrt, tan, tau
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.integrate import solve_ivp


def crossing(ramp, lag, level):
    def pressure(t):
        driven = min(t, ramp)
        return (driven - lag*(1-exp(-driven/lag))*exp(-(t-driven)/lag))/ramp
    return brentq(lambda t: pressure(t)-level, 0, .2)


def modes(fraction):
    def determinant(length, hz):
        a, b = tau*hz/344*length, tau*hz/344*.065
        return cos(a)*sin(b)+fraction*sin(a)*cos(b)
    length = brentq(determinant, .49, .99, args=(172,))
    return [brentq(lambda hz: determinant(length, hz), lo, hi)
            for lo, hi in zip(np.arange(.5, 920), np.arange(1.5, 921))
            if determinant(length, lo)*determinant(length, hi) < 0][:3]


def controls(opened, swept, tract, clearance, shared, jitter):
    k = tau*200/344
    # Parallel open or blind chimney and open outlet at the observation plane.
    hole = (.003/.01)**2*(1/tan(.02*k) if opened else -tan(.02*k))
    def regulator(t, state):
        r, p = state
        return [-20*r+10*p, 10*(r-p)-1000*sqrt(1+p/800)]
    pressure = solve_ivp(regulator, (0, .01), [0., 0.], atol=1e-12, rtol=1e-12)
    return np.array([1/(1/tan(.2*k)+hole), .001+(.0002 if swept else 0),
                     tan(k*tract), (.002+2*.01)*clearance,
                     pressure.y[1,-1] if shared else 0.,
                     jitter/.005])
