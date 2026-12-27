"""Independent phase, propagation and ring-down observations."""
from math import pi, tau

import numpy as np
from scipy.linalg import expm
from scipy.signal import lfilter

from submediant.component_model import RATE
from submediant.pluck_transfer import MovingString


def impulse_modes(pole, mix, corrected):
    impulse = np.zeros(128)
    impulse[0] = 1
    if pole:
        impulse = lfilter([-pole, 1], [1, -pole], impulse)
    impulse = np.convolve([1-mix, mix], impulse)
    angle = tau*np.arange(8193)/16384
    phase = np.unwrap(np.angle(np.fft.rfft(impulse, 16384)))
    delay = 24 + (np.interp(tau/24, angle, phase)*24/tau if corrected else 0)
    return RATE*np.interp(np.arange(1, 5)*tau, angle*delay-phase, angle)/tau


def grid_trace(horizontal, vertical):
    x = np.sin(pi*horizontal*np.arange(13)/12)
    y = np.sin(pi*vertical*np.arange(9)/8)
    field = np.outer(x, y)
    field[[0, -1]] = 0.
    field[:, [0, -1]] = 0.
    previous, out = field.copy(), []
    for _ in range(64):
        out.append(field[6, 4])
        new = np.zeros_like(field)
        new[1:-1, 1:-1] = (.5*(field[2:, 1:-1]+field[:-2, 1:-1]
                               +field[1:-1, 2:]+field[1:-1, :-2])-previous[1:-1, 1:-1])
        previous, field = field, new
    return np.array(out)


def decay_time(loop, period, gain):
    periods = int(.2*RATE/period)
    angle = tau*np.arange(period)/period
    signal = np.zeros(periods*period)
    signal[:period] = np.sin(angle)
    y = loop.render(signal, np.full(signal.size, period-.5), 1., .5, gain, .9996)
    amplitude = abs(y.reshape(-1, period) @ np.exp(-1j*angle))
    t = np.arange(periods)*period/RATE
    use = t >= .02
    slope = np.polyfit(t[use], 20*np.log10(amplitude[use]), 1)[0]
    return -60/slope


def branch_reference(loss, bending, overlay=False):
    diff = np.diff(np.eye(9), axis=0)
    curvature = np.diff(diff, axis=0)
    stiffness = 2250000*diff.T@diff+bending*curvature.T@curvature
    stiffness[[0, 8], [0, 8]] += (tau*np.array([170., 220.]))**2
    if overlay:
        stiffness[0, :] = 0
        stiffness[0, 0] = (tau*170)**2
    drag = np.diag([2.]*8+[loss])
    generator = np.block([[np.zeros((9, 9)), np.eye(9)], [-stiffness, -drag]])
    advance = expm(generator/RATE)
    state = np.eye(18)[9]
    traces = []
    for _ in range(1200):
        traces.append(state[[9, 17]])
        state = advance @ state
    return np.array(traces).T


def relative(value, target):
    return np.linalg.norm(value-target)/np.linalg.norm(target)
