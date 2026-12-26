"""Keyboard scale breaks and partials of piecewise stiff wound wires."""
from dataclasses import dataclass
from math import pi

import numpy as np
from scipy.linalg import eigh
from scipy.optimize import brentq

from .component_model import integer, number, require


@dataclass(frozen=True)
class BrokenScale:
    first_plain: int
    wound_lengths_m: tuple[tuple[int, float], ...]
    length_at_108_m: float
    octave_ratio: float

    def __post_init__(self):
        integer(self.first_plain, 22, 108, 'scale break')
        number(self.length_at_108_m, .01, 1., 'top length')
        number(self.octave_ratio, 1., 3., 'length ratio')
        require(type(self.wound_lengths_m) is tuple and len(self.wound_lengths_m) >= 2
                and all(type(row) is tuple and len(row) == 2 for row in self.wound_lengths_m),
                'Expected winding anchors')
        previous = -1
        for key, length in self.wound_lengths_m:
            integer(key, previous+1, self.first_plain-1, 'wound key')
            number(length, .01, 5., 'wound length')
            previous = key

    def length_m(self, key: int):
        integer(key, 21, 108, 'piano key')
        if key >= self.first_plain:
            return self.length_at_108_m*self.octave_ratio**((108-key)/12)
        return float(np.interp(key, *zip(*self.wound_lengths_m)))


@dataclass(frozen=True)
class WireJacket:
    length_m: float
    front_m: float
    back_m: float
    bare_mass_ratio: float
    bare_rigidity_ratio: float

    def __post_init__(self):
        number(self.length_m, .01, 5., 'length')
        number(self.front_m, 0., self.length_m, 'front setback')
        number(self.back_m, 0., self.length_m, 'rear setback')
        require(self.front_m+self.back_m < self.length_m, 'Missing winding')
        number(self.bare_mass_ratio, .01, 1., 'bare mass ratio')
        number(self.bare_rigidity_ratio, .01, 1., 'bare bending ratio')


class WindingSolver:
    def uniform(self, length_m: float, tension_n: float, flexible_hz: float,
                stiffness: float, count: int):
        """Use the frequency of the ideal flexible string as the pitch input."""
        number(length_m, .01, 5., 'length')
        number(tension_n, 1., 5000., 'tension')
        number(flexible_hz, 10., 5000., 'flexible frequency')
        number(stiffness, 0., 1., 'stiffness')
        integer(count, 1, 512, 'partial count')
        k = np.arange(1, count+1)
        return tension_n/(2*length_m*flexible_hz)**2, flexible_hz*k*np.sqrt(1+stiffness*k*k)

    def ratios(self, wire: WireJacket, stiffness: float, count: int, terms: int, anchor: int):
        """Tune bending at one upper partial, then predict the remaining ratios."""
        integer(terms, 2, 512, 'sine terms')
        integer(count, 2, terms, 'partial count')
        integer(anchor, 2, count, 'calibration partial')
        number(stiffness, 1e-8, .1, 'anchor stiffness')
        n = np.arange(1, terms+1)
        # Integrate normalised sine products over the two bare intervals.
        def primitive(k):
            return k*(np.sinc(k*(n[:, None]-n))-np.sinc(k*(n[:, None]+n)))
        bare = np.eye(terms)+primitive(wire.front_m/wire.length_m)-primitive(1-wire.back_m/wire.length_m)
        mass = np.eye(terms)+(wire.bare_mass_ratio-1)*bare
        k2 = (pi*n)**2
        tension = np.diag(k2)
        flex = (np.eye(terms)+(wire.bare_rigidity_ratio-1)*bare)*np.outer(k2, k2)

        def frequencies(b):
            values = eigh(tension+b*flex, mass, subset_by_index=(0, count-1), eigvals_only=True)
            return np.sqrt(values/values[0])

        target = anchor*np.sqrt((1+anchor**2*stiffness)/(1+stiffness))
        coefficient = brentq(lambda b: frequencies(b)[anchor-1]-target,
                             0., 4*stiffness/pi**2, xtol=1e-15)
        return frequencies(coefficient)
