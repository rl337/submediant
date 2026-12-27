"""Independent continuous grip, dense rim and adaptive collision targets."""
from math import cos, exp, pi, sqrt
from pathlib import Path
import json
import numpy as np
from scipy.integrate import quad, solve_ivp


def grip(radius, width):
    rows = []
    for n in range(1, 5):
        def mode(r):
            return cos(n*pi*r)
        launch = quad(mode, radius-width, radius+width)[0]/(2*width)
        loss = quad(lambda t: 40*mode(.2+.65*t/.08)**2, 0, .08)[0]
        rows.append([launch, launch*exp(-.08*(n+1)-loss)])
    return rows


def rim(wobble, air):
    # Contact has cos(theta) < -clearance/tilt. Integrate nonlinear
    # squeeze and reaction over the full circumference independently.
    cosine = np.cos(2*pi*np.arange(16384)/16384)
    forces, arc = [], []
    for i in range(960):
        t = (i+.5)/48000
        tilt = .00045+wobble*.00022*np.sin(80*pi*t)
        clearance = abs(t-.01)*.13-.0003
        arc.append(float(np.arccos(np.clip(clearance/tilt, -1, 1))/pi))
        if i >= 480:
            gap = clearance+tilt*cosine
            forces.append(np.mean(12000*np.maximum(-gap, 0)
                                  -air*4*.13/(1+np.maximum(gap, 0)/.0002)**2))
    return [float(np.sum(forces)/48000), arc]


def hit(mass, stiffness, power, memory, speed):
    def reaction(x, v):
        return np.maximum(0, stiffness*np.maximum(x, 0)**(power-1)*(x+power*memory*v))
    def leave(t, state):
        return state[0]
    leave.direction = -1
    leave.terminal = True
    scale = (mass*speed**(1-power)/stiffness)**(1/(1+power))
    sol = solve_ivp(lambda t, y: (y[1], -reaction(*y)/mass), (0, 10*scale), (0, speed),
                    events=leave, dense_output=True, method='DOP853', rtol=1e-11,
                    atol=1e-15, max_step=scale/100)
    assert sol.success and sol.status == 1
    x, v = sol.sol(np.linspace(0, sol.t[-1], 10001))
    if mass < 1e-6:
        assert max(x) < 50e-6
    return [mass*(speed-v[-1]), max(reaction(x, v)), sol.t[-1]]


rows = [hit(*args) for args in ((.05, 2e8, 1.5, 0, .6),
                                (.6e-6, 4/3*3.5e9*sqrt(17.8e-6), 1.5, 0, .05),
                                (.01, 1e9, 2.5, 40e-6, 1))]
touches = [grip(r, w) for r in (.18, .55, .9) for w in (.01, .04, .08, .06)]
hats = [rim(w,a) for w,a in ((1, 1), (1, 0), (0, 1))]
target = Path('tests/fixtures/cymbals')
np.asarray([arc for _, arc in hats], dtype='<f8').tofile(target/'arc.f64')
(target/'control.json').write_text(json.dumps(dict(hits=rows, grips=touches,
                                                  release=[x for x, _ in hats]), indent=2)+'\n')
