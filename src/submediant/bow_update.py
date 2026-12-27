"""Contact-linearized modal motion inspired by FastBowedString.

See the bow update study for attribution and the limits of the string model.
"""
from dataclasses import dataclass
from math import exp, isfinite, pi, sqrt, tau

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class BowDrive:
    speed_m_s: float
    load: float
    shape_s2_m2: float

    def __post_init__(self):
        require(isfinite(self.speed_m_s) and 0 <= self.load < np.inf
                and 0 < self.shape_s2_m2 < np.inf, 'Invalid bow drive')


@dataclass(frozen=True)
class TensionString:
    length_m: float
    density_kg_m3: float
    radius_m: float
    tension_n: float

    def __post_init__(self):
        require(all(0 < x < np.inf for x in vars(self).values()), 'Invalid string geometry')

    def spectrum(self, cutoff_hz: float):
        """Pinned ends, tension only. Air loss follows the scalar processor."""
        fundamental = sqrt(self.tension_n/(self.density_kg_m3*pi*self.radius_m**2))/(2*self.length_m)
        require(fundamental <= cutoff_hz < np.inf, 'Unresolved string')
        omega = tau*fundamental*np.arange(1, int(cutoff_hz/fundamental)+1)
        viscosity = 1.619e-5
        damping = 2*1.225/(self.density_kg_m3*self.radius_m)*(
            viscosity/self.radius_m+np.sqrt(2*viscosity*omega))
        return omega, damping

    def projection(self, location: float, modes: int):
        require(0 < location < 1, 'Expected an interior fractional position')
        integer(modes, 1, 100000, 'string modes')
        return sqrt(2/self.length_m)*np.sin(pi*location*np.arange(1, modes+1))


class BowTangent:
    """Force on the string and the negative of its derivative with slip speed."""

    def coefficients(self, drive: BowDrive, slip: float):
        scaled = drive.shape_s2_m2*slip*slip
        gain = drive.load*sqrt(2*drive.shape_s2_m2)*exp(.5-scaled)
        return -gain*slip, gain*(1-2*scaled)


class ModalBow:
    def __init__(self, tangent: BowTangent):
        self.tangent = tangent

    def motion(self, omega, damping, contact, drive: BowDrive, rate_hz: int, frames: int):
        """Advance from rest. Each row gives displacement then velocity after the step."""
        integer(rate_hz, 1, 768000, 'bow clock')
        integer(frames, 1, 10000000, 'bow frames')
        w, decay, a = (np.asarray(x, float) for x in (omega, damping, contact))
        require(w.ndim == 1 and w.size and w.shape == decay.shape == a.shape
                and ((0 < w) & (w < pi*rate_hz)).all() and np.isfinite(a).all()
                and ((0 <= decay) & (decay < rate_hz)).all(), 'Invalid modal basis')
        dt = 1/rate_hz
        square = w*w
        # Eliminate midpoint displacement and solve for the velocity increment.
        inverse = 1/(1+(.5*dt)**2*square)
        response = inverse*a
        mobility = a@response
        q, v = np.zeros_like(w), np.zeros_like(w)
        history = np.empty((frames, 2*w.size))
        for row in history:
            force, slope = self.tangent.coefficients(drive, a@v-drive.speed_m_s)
            weight = .5*dt*slope
            pivot = 1+weight*mobility
            require(isfinite(pivot) and abs(pivot) > 1e-12, 'Singular bow tangent')
            free = dt*inverse*(a*force-decay*v-square*(q+.5*dt*v))
            delta = free-response*(weight*(a@free)/pivot)
            q += dt*(v+.5*delta)
            v += delta
            row[:w.size], row[w.size:] = q, v
        require(np.isfinite(history).all(), 'Nonfinite modal state')
        return history


class BowUpdateConfig(Config):
    def get_bow_tangent_class(self): return BowTangent
    def get_modal_bow_class(self): return ModalBow

    def configure(self):
        super().configure()
        self.register(BowTangent, self.get_bow_tangent_class(), singleton=True)
        self.register(ModalBow, self.get_modal_bow_class(), singleton=True)
