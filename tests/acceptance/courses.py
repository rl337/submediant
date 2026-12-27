"""Analytic flight, shared partial, energy and paired bridge observations."""
from hashlib import sha256
from itertools import combinations
from math import acos, pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.linalg import expm

from submediant.component_model import RATE, require
from .transfers import relative


def contact_target(peak, engaged):
    """Join the two exact half-arcs at the clearance crossing, repeat by symmetry."""
    gap, mass, spring = .0005, .002, 2000.
    omega = tau*200*2**(1/12)
    stiffness = mass*omega**2
    work = (stiffness-mass*(tau*200)**2)*peak**2/2
    if peak <= gap or not engaged:
        return work, np.zeros(480)
    contact = sqrt((stiffness+spring)/mass)
    center = spring*gap/(stiffness+spring)
    leave = acos((gap-center)/(peak-center))/contact
    free_peak = sqrt(peak**2+spring*(peak-gap)**2/stiffness)
    half = leave+acos(-gap/free_peak)/omega
    distance = abs((np.arange(480)/RATE+half) % (2*half)-half)
    position = center+(peak-center)*np.cos(contact*distance)
    return work, np.where(distance < leave, spring*(position-gap), 0.)


def beat_metrics(trace):
    power = abs(trace)**2
    spectrum = abs(np.fft.rfft(power-power.mean()))
    return abs(trace[0]), float(np.ptp(power)), int(np.argmax(spectrum))


def segment_target(semitones, method):
    """Hold force on a first-order linear system, switch to its homogeneous flow."""
    ratio = 2**(semitones/12)
    length = .6 if method == 'press' else .6/ratio
    other = .8-length if method == 'move' else .2
    tension = 72*ratio**2 if method == 'press' else 72.
    if method == 'press':
        other += (tension-72)/4000
    lengths = np.array([length, other])
    mass = lengths*.001
    stiffness = pi**2*tension/(2*lengths)
    generator = np.zeros((5, 5))
    generator[:2, 2:4] = np.eye(2)
    generator[2:4, :2] = -(np.diag(stiffness)+60*np.array([[1, -1], [-1, 1]]))/mass[:, None]
    generator[2, 4] = 1/mass[0]
    step = expm(generator/RATE)
    state = np.zeros(5)
    energies = []
    for tick in range(480):
        state[-1] = float(tick < 12)
        state = step@state
        energies.append((mass*state[2:4]**2+stiffness*state[:2]**2)/2)
    return np.asarray(energies).T


def separation(traces):
    return min(relative(a, b) for a, b in combinations(traces, 2))


def host():
    data = (Path(__file__).resolve().parents[1]/'fixtures/courses/bridges.f32').read_bytes()
    require(sha256(data).hexdigest() ==
            '70e61b08ce3532a88c703aaee981159de2a700f35f128e351804ffe5681e226e',
            'Changed two-string comparison')
    return np.frombuffer(data, '<f4').astype(float).reshape(2, 6144, 2).transpose(0, 2, 1)
