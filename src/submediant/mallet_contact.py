"""Moving elastic mallet on a modal surface, through first separation.

PMS mallet (e788369) and Pajupilli bars (066976b) motivated separating
the hammer and surface motion from a prescribed excitation pulse.
"""
from dataclasses import dataclass
from math import isfinite, tau

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class Separation:
    duration_s: float
    energies_j: tuple[float, ...]


class MalletContact:
    """Velocity Verlet with modal motion referred to unit participation."""
    def strike(self, frequencies_hz, participation_squared, modal_mass_kg: float,
               mallet_kg: float, stiffness: float, speed_m_s: float, rate_hz: int,
               max_steps: int) -> Separation:
        weights = np.asarray(participation_squared, float)
        hz = np.asarray(frequencies_hz, float)
        require(type(rate_hz) is int and rate_hz > 0 and type(max_steps) is int and max_steps > 0
                and weights.ndim == 1 and weights.shape == hz.shape and weights.size
                and np.isfinite(weights).all() and (weights >= 0).all() and weights.any()
                and (hz > 0).all() and (tau*hz < 2*rate_hz).all()
                and all(isfinite(v) and v > 0 for v in (modal_mass_kg, mallet_kg, stiffness, speed_m_s)),
                "Invalid or unresolved modal contact")
        omega2 = (tau*hz)**2
        q = np.zeros_like(weights)
        v = np.zeros_like(weights)
        position = force = compression = 0.
        dt = 1/rate_hz
        for index in range(max_steps):
            speed_m_s -= .5*dt*force/mallet_kg
            half_v = v + .5*dt*(force/modal_mass_kg - omega2*q)
            position += dt*speed_m_s
            end_q = q + dt*half_v
            gap = position - weights @ end_q
            force = stiffness*max(0., gap)**1.5
            speed_m_s -= .5*dt*force/mallet_kg
            end_v = half_v + .5*dt*(force/modal_mass_kg - omega2*end_q)
            if gap <= 0.:
                f = compression/(compression-gap)
                velocity, displacement = v+f*(end_v-v), q+f*(end_q-q)
                energy = .5*modal_mass_kg*weights*(velocity**2 + omega2*displacement**2)
                return Separation((index+f)*dt, tuple(energy))
            q, v, compression = end_q, end_v, gap
        raise ValueError("Mallet did not separate within the requested interval")


class MalletConfig(Config):
    def get_mallet_contact_class(self): return MalletContact

    def configure(self):
        super().configure()
        self.register(MalletContact, self.get_mallet_contact_class(), singleton=True)
