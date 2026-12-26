"""Independent electrical, propagation and string identification controls."""
from math import pi, sin, sqrt, tau

import numpy as np

from submediant.guitar_scale import CourseFit, StringCourse
from submediant.wire_mechanics import WireMechanics
from submediant.circuit_response import TapScanner
from submediant.pickup_observation import CircularRadiation, ElectricPickup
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


OBSERVATIONS = {
    'reed_pair': ('growth', 'current', 'voltage', 'missing', 'split'),
    'cross_clearance': ('growth', 'energy_ratio', 'motion', 'drift', 'refinement', 'linear'),
    'orbit_scanner': ('pressure', 'mono', 'parked', 'flat'),
    'fit_courses': ('pitch', 'decay', 'solid', 'lossless'),
}


def error(value, target):
    return np.linalg.norm(value-target)/np.linalg.norm(target)


class PickupsActions:
    def __init__(self, pickup: ElectricPickup, orbit: CircularRadiation, scanner: TapScanner,
                 wire: WireMechanics, fitter: CourseFit):
        self.pickup, self.orbit, self.scanner = pickup, orbit, scanner
        self.wire, self.fitter = wire, fitter

    def reed_pair(self):
        def bar(bank):
            return self.pickup.bar_voltage(bank, 680e3, 240e-12, 48000)

        rows, ratios = [], []
        for width in (.001, .0005):
            x, v, expected, voltage = reed_reference(width)
            amps = self.pickup.slot_current(x, v, width, width/4, .1, 8e-10)
            actual = bar(amps)
            ratios.append([harmonic(key, 2*k)/harmonic(key, k)
                           for key, k in zip(amps, (20, 35), strict=True)])
            rows.append((error(amps, expected), error(actual, voltage),
                         error(expected[0], expected.sum(axis=0)),
                         error(bar(amps[:1])+bar(amps[1:]), actual)))
        current, voltage, missing, split = zip(*rows)
        return dict(growth=min(np.divide(ratios[1], ratios[0])), current=max(current),
                    voltage=max(voltage), missing=min(missing), split=max(split))

    def cross_clearance(self):
        energies, growth, mismatch, drift, refinement, linear = [], [], [], [], [], []
        for spring in (20000, 80000):
            levels, traces = [], []
            for gap in (.002, .004):
                magnitudes = []
                for steps in (2, 4):
                    x, reaction, transverse, axial = self.wire.axial_motion(
                        .002, 200, .35, spring, .01, 1, 48000, 2400, steps)
                    voltage = self.pickup.clearance_voltage(x, gap, 1.)
                    magnitudes.append(harmonic(voltage, 20))
                    drift.append(max(abs((transverse+axial)/.001-1)))
                traces.append(np.stack((x, reaction, transverse, axial)))
                levels.append(magnitudes[-1])
                refinement.append(abs(magnitudes[0]/magnitudes[1]-1))
            energies.append(max(axial))
            growth.append(levels[0]/levels[1])
            mismatch.append(abs(traces[0]-traces[1]).max())
            linear.append(harmonic(x/.002, 20)/levels[0])
        return dict(growth=min(growth), energy_ratio=max(energies)/min(energies),
                    motion=max(mismatch), drift=max(drift), refinement=max(refinement),
                    linear=max(linear))

    def orbit_scanner(self):
        taps, angles, target = scanner_reference()
        weights = np.array([self.scanner.weights(9, i/1023) for i in NODES])

        def field(inputs):
            return np.array([[self.orbit.propagate(pair, 600, a/tau, .12, 1., 343)
                              for a in angles] for pair in inputs])

        source = weights @ taps
        actual = field(source)
        flat = field(weights.sum(axis=-1))
        return dict(pressure=abs(actual-target).max(),
                    mono=abs(field(source[:, [0, 0]])-target).max(),
                    parked=abs(actual[:, :1]-target).max(), flat=abs(flat-flat[:1]).max())

    def fit_courses(self):
        rows = []
        for case in balance():
            hz = tuple(lattice(case, 0, n)[0] for n in range(1, 7))
            course = self.fitter.identify(.65, case[0], 2e11, hz, 4, lattice(case, 0, 4)[1])
            rows.append(misses(course, case))
        density = case[0]/.65
        solid = StringCourse(.65, density, sqrt(4*density/(7850*pi)), 2e11, 0.)
        pitch, decay = zip(*rows)
        wrong_pitch, lossless = misses(solid, case)
        return dict(pitch=max(pitch), decay=max(decay), solid=wrong_pitch, lossless=lossless)
