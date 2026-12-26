"""Independent electrical, propagation and string identification controls."""
from math import pi, sin, sqrt, tau

import numpy as np

from submediant.guitar_scale import StringCourse
from .circuits import capture, NODES


def reed_reference(width):
    omega = tau*np.array([[200.], [350.]])
    phase = omega*np.arange(4800)/48000
    motion = .00012*np.sin(phase)
    speed = .00012*omega*np.cos(phase)

    def charge(t):
        u = .25+.00012*np.sin(phase+omega*t)/width
        return 8e-10/(1+u*(u+.1))

    current = (charge(1e-9)-charge(-1e-9))/2e-9
    impulse = np.exp(-np.arange(4800)/(48000*680e3*240e-12))/(48000*240e-12)
    voltage = np.convolve(current.sum(axis=0), impulse)[:4800]
    return motion, speed, current, voltage


def harmonic(signal, index):
    return abs(np.fft.rfft(signal, axis=-1)[..., index])*2/signal.shape[-1]


def scanner_reference():
    taps = np.exp(1j*np.arange(9)*.63)
    mixtures = capture()[1] @ taps
    angles = np.arange(4)*pi/2
    positions = .12*np.exp(1j*angles[:, None])
    distance = abs(positions-[1., -1.])
    pressure = mixtures[:, None, :]*np.exp(-1j*tau*600*distance/343)/distance
    return taps, angles, pressure


def balance():
    # Total mass includes the wrap. Only the core enters the bending term.
    for core, wrap, tension, tangent in ((.0003, 0., 65., .002), (.0004, .004, 85., .004)):
        area = pi*core**2/4
        mass = .65*(7850*area+wrap)
        yield mass, tension, 2e11*area**2/(4*pi), tangent


def lattice(case, fret, mode):
    mass, tension, rigidity, tangent = case
    spacing = .65*2**(-fret/12)/4096
    eigenvalue = (2*sin(mode*pi/8192)/spacing)**2
    stiffness = rigidity*eigenvalue**2
    inertia = mass/.65
    omega = sqrt((tension*eigenvalue+stiffness)/inertia)
    return omega/tau, tangent*stiffness/(2*omega*inertia)


def misses(course, case):
    pitch, decay = [], []
    for fret in (5, 12):
        for mode in range(1, 9):
            hz, loss = lattice(case, fret, mode)
            f, d = course.partial(lattice(case, 0, 1)[0], fret, mode)
            pitch.append(abs(1200*np.log2(f/hz)))
            decay.append(abs(d/loss-1))
    return max(pitch), max(decay)
