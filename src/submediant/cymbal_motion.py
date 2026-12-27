"""Offline radial plate attenuation, imposed rim motion and impact resolution.

See luthier2-cymbal-motion for Pajupilli, PMS, DustyTable and Los Platos
provenance and the limits of the reduced models.
"""
from dataclasses import dataclass
from math import isfinite, pi

import numpy as np
from pyiv import Config

from .component_model import integer, require
from .felt_contact import FeltLaw


class RadialGrip:
    """Uniform footprint on cosine modes. The grip acts at a moving point."""

    def response(self, radius: float, half_width: float, losses_per_s, grip_radius,
                 pressure_loss_per_s: float, rate_hz: int):
        losses, path = np.asarray(losses_per_s), np.asarray(grip_radius)
        require(0 < half_width <= radius <= 1-half_width and
                losses.ndim == path.ndim == 1 and losses.size and path.size
                and np.isfinite(losses).all() and (losses >= 0).all()
                and ((0 <= path) & (path <= 1)).all()
                and 0 <= pressure_loss_per_s < np.inf and 0 < rate_hz < np.inf,
                'Invalid strike patch, grip trajectory or damping')
        order = np.arange(1, losses.size+1)
        launch = np.cos(pi*order*radius)*np.sinc(order*half_width)
        local = np.cos(pi*np.outer(order, path))**2
        integral = (losses*path.size+pressure_loss_per_s*local.sum(axis=1))/rate_hz
        return launch, launch*np.exp(-integral)


@dataclass(frozen=True)
class RimSeat:
    spring_n_m: float
    squeeze_ns_m: float
    leakage_m: float

    def __post_init__(self):
        require(0 < self.spring_n_m < np.inf and 0 <= self.squeeze_ns_m < np.inf
                and 0 < self.leakage_m < np.inf, 'Invalid seat or leakage')


class AnnularContact:
    """Circumferential mean forces for imposed motion and signed center speed."""

    def sweep(self, seat: RimSeat, clearance_m, tilt_height_m, closing_m_s, sectors: int):
        integer(sectors, 4, 65536, 'rim sector count')
        positions, tilt, speed = map(np.asarray, (clearance_m, tilt_height_m, closing_m_s))
        require(positions.ndim == 1 and positions.size and positions.shape == tilt.shape == speed.shape
                and np.isfinite((positions, tilt, speed)).all(), 'Invalid seat trajectory')
        azimuth = np.cos((np.arange(sectors)+.5)*2*pi/sectors)
        fractions, forces = np.empty((2, len(speed)))
        for i, center in enumerate(positions):
            gaps = center+tilt[i]*azimuth
            fractions[i] = np.count_nonzero(gaps < 0)/sectors
            vent = 1+np.maximum(gaps, 0)/seat.leakage_m
            spring = -seat.spring_n_m*np.minimum(gaps, 0)
            forces[i] = np.mean(spring+seat.squeeze_ns_m*speed[i]/vent**2)
        return fractions, forces


@dataclass(frozen=True)
class Collision:
    impulse_ns: float
    peak_n: float
    duration_s: float
    minimum_n: float


class NormalImpact:
    """Unilateral power-law contact on a stationary boundary, no preload."""

    def resolve(self, law: FeltLaw, speed_m_s: float, rate_hz: int, limit: int) -> Collision:
        require(isfinite(speed_m_s) and speed_m_s > 0 and type(rate_hz) is int and rate_hz > 0
                and type(limit) is int and limit > 0, 'Invalid impact drive')
        x, v, h = 0., speed_m_s, 1/rate_hz
        peak = minimum = impulse = 0.
        for step in range(1, limit+1):
            a = law.force(x, v, 0.)
            v2 = v-h*a/(2*law.mass_kg)
            b = law.force(x+h*v/2, v2, 0.)
            v3 = v-h*b/(2*law.mass_kg)
            c = law.force(x+h*v2/2, v3, 0.)
            v4 = v-h*c/law.mass_kg
            d = law.force(x+h*v3, v4, 0.)
            increment = h*(a+2*b+2*c+d)/6
            x += h*(v+2*v2+2*v3+v4)/6
            v -= increment/law.mass_kg
            peak = max(peak, a, b, c, d)
            minimum = min(minimum, a, b, c, d)
            impulse += increment
            if x <= 0 and v < 0:
                return Collision(impulse, peak, step*h, minimum)
        raise ValueError('No separation within impact horizon')


class PressureDecay:
    """Per-tick pressure gains for modal and wash channels before noise cutoff."""

    def envelopes(self, pressure):
        level = np.asarray(pressure, dtype=float)
        require(level.ndim == 1 and level.size and ((0 <= level) & (level <= 1)).all(),
                'Expected normalized finger pressure')
        soft = .02*np.maximum(level-.3, 0)**2
        damping = np.where(level[:, None] > .7, level[:, None]*[.08, .10],
                           soft[:, None]*[1., 1.2])
        return np.cumprod(1-damping, axis=0)


class CymbalMotionConfig(Config):
    def get_radial_grip_class(self): return RadialGrip
    def get_annular_contact_class(self): return AnnularContact
    def get_normal_impact_class(self): return NormalImpact
    def get_pressure_decay_class(self): return PressureDecay

    def configure(self):
        super().configure()
        self.register(RadialGrip, self.get_radial_grip_class(), singleton=True)
        self.register(AnnularContact, self.get_annular_contact_class(), singleton=True)
        self.register(NormalImpact, self.get_normal_impact_class(), singleton=True)
        self.register(PressureDecay, self.get_pressure_decay_class(), singleton=True)
