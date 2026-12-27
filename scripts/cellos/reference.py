"""Independent float64 controls. Run with PYTHONPATH=src:tests."""
import json
from math import pi, sin, tau
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from acceptance.cellos import bursts, phase_errors, transmission, travel


def body(center, coupling):
    offsets = 2*pi*(np.linspace(155.1, 215.1, 13)-center)
    damping = pi*center/13.4

    def derivative(t, state):
        x, y, a, b = state.reshape(4, 13)
        gain = 70*(1-x*x-y*y)
        return np.r_[gain*x-coupling*b, gain*y+coupling*a,
                     coupling*(-y)-damping*a+offsets*b, coupling*x-damping*b-offsets*a]

    initial = np.repeat([1., 0., .0001, 0.], 13)
    solution = solve_ivp(derivative, (0., 2.), initial, t_eval=np.arange(2000)/1000,
                         method='DOP853', rtol=1e-11, atol=1e-13)
    assert solution.success
    x, y, _, _ = solution.y.reshape(4, 13, -1)
    return bursts(x+1j*y)


def pad(mode, flexible):
    # Full histories with fixed-end sign inversions on both returns.
    outgoing = np.zeros((2, 10000))
    outgoing[0, :400] = np.sin(tau*mode*np.arange(-400, 0)/240)
    incident = []
    displacement = 0.
    for n in range(9600):
        play = 240*2**(-sin(tau*5*n/48000)/60)
        delays = play, 336-play
        a, b = [-.999*np.interp(n+400-length, np.arange(n+400), line[:n+400])
                for length, line in zip(delays, outgoing)]
        incident.append(a)
        if flexible:
            # Solve (2+10)*(d_new-d_old)/dt + K*d_new = 2*(a+b).
            updated = (2*(a+b)+12*48000*displacement)/(50000+12*48000)
            speed = (updated-displacement)*48000
            displacement = updated
        else:
            speed = 0.
        outgoing[:, n+400] = speed-a, speed-b
    return transmission(np.array(incident), outgoing[1, 400:])


if __name__ == '__main__':
    for period in (320, 240):
        d = travel(period, 30, 48000)
        for tap in (d, period):
            print(period, phase_errors(np.exp(1j*tau*(np.arange(48000)-tap)/period), d, period))
        print('free final RMS', .15*.98**10/np.sqrt(2))
    result = dict(bridge=[body(hz, g) for hz in (175.1, 195.1) for g in (0., 60.)],
                  stop=[pad(n, on) for n in (5, 8) for on in (False, True)])
    print(result)
    Path('tests/fixtures/cellos/reference.json').write_text(json.dumps(result, indent=2)+'\n')
