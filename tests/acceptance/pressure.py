"""Independent analytical controls for complex spectra and reduced lip motion."""
from math import cos, pi, sin, sqrt

import numpy as np
from scipy.optimize import brentq

from submediant.component_model import require

from .outlet import observations


W, L = 400*pi, 320*pi


def doublet(spacing):
    frequencies = np.arange(350., 476.)
    hold = (frequencies >= 400+spacing/3) & (frequencies <= 400+2*spacing/3)
    s = 2j*pi*frequencies
    response = np.zeros_like(s)
    poles, residues = [], []
    for frequency, damping, gain, offset in [(400, .01, 2., 400), (400+spacing, .012, 1.5, -200)]:
        omega = 2*pi*frequency
        pole = omega*(-damping+1j*sqrt(1-damping**2))
        poles.append(pole)
        residues.append((pole*gain+offset)/(2*(pole+damping*omega)))
        response += (s*gain+offset)/(s*s+2*s*omega*damping+omega**2)
    return frequencies, response, hold, np.array(poles), np.array(residues)


def tube(extension):
    hz = np.arange(110, 711, 30)
    angle = 2*pi*hz*(.43+extension)/344
    pressure = np.cos(angle)
    flow = 1j*np.sin(angle)
    return np.column_stack((pressure, flow))


def hopf(cup, theta):
    # Eliminate b using the imaginary part, then solve the real polynomial in omega².
    c = 1+cup/50

    def drive(r):
        return -(.24*L*(W**2-c*r)+40*(L**2-r))/(100*L**2*cos(theta))

    def real(r):
        return (W**2-c*r)*(L**2-r)-40*.24*L*r-100*drive(r)*r*L**2*sin(theta)/W

    r = brentq(real, (.24*L*W**2+40*L**2)/(.24*L*c+40), 2*W**2)
    return 3000*drive(r), sqrt(r)/(2*pi)


def growth(pressure):
    roots = np.roots(np.polyadd(np.polymul([1, 40, W**2], [1, .24*L, L**2]),
                                [100*pressure/3000*L**2, 0]))
    return max(roots.real)


def wave_inputs(width, a, b):
    def truth(t, x):
        return np.array([a*np.exp(-.5*((t-x-70)/width)**2),
                         b*np.exp(-.5*((t+x-110)/width)**2)])

    known = truth(np.arange(288), 0.)
    pressure = np.column_stack([truth(np.arange(289)-.5, x).sum(axis=0)
                                for x in (-.5/.975, .5/.975)])
    z = 1.18*349.5/(np.pi*.0095**2)
    return known, pressure, (known[0]-known[1])/z, z


def score_pulse(provider, width, a, b):
    truth, pressure, flow, z = wave_inputs(width, a, b)
    def estimate(q):
        r = provider.separate(pressure.copy(), q.copy(), z)
        return np.stack((r.outgoing_pa, r.incoming_pa))
    measured = estimate(flow)
    return [float(np.max(abs(measured-truth))),
            int(max(abs(np.argmax(abs(x))-np.argmax(abs(y))) for x, y in zip(truth, measured) if x.any())),
            float(np.max(abs(estimate(-flow)-truth)))]
