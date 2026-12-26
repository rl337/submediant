"""Lossless wind fields, compensating delays and normalized membrane reaction."""
from dataclasses import dataclass
from math import atan2, cos, exp, pi, sin, tau

import numpy as np
from pyiv import Config
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from .component_model import require
from .wind_acoustics import AirProperties, Cylinder


@dataclass(frozen=True)
class Frustum:
    length_m: float
    entrance_m: float
    exit_m: float

    def __post_init__(self):
        values = (self.length_m, self.entrance_m, self.exit_m)
        require(all(v > 0 and np.isfinite(v) for v in values), 'Invalid path dimensions')

    def missing_volume(self):
        require(self.exit_m > self.entrance_m, 'Expected expanding cone')
        distance = self.length_m*self.entrance_m/(self.exit_m-self.entrance_m)
        return pi*self.entrance_m**2*distance/3


class DuctField:
    """March from the open end to the player with positive flow toward the bell."""
    def field(self, path: Frustum, air: AirProperties, hz, distances_m, load):
        distance = np.asarray(distances_m, float)
        f = np.asarray(hz, float)
        require(np.all(f > 0) and np.isfinite(f).all() and np.isfinite(load).all()
                and np.all((distance >= 0) & (distance <= path.length_m)), 'Invalid field query')
        k = tau*f/air.speed_m_s
        slope = (path.entrance_m-path.exit_m)/path.length_m
        radius = path.exit_m + slope*distance
        # Radius times pressure solves the constant-area wave equation.
        a = path.exit_m*load
        b = slope*load/k + 1j*air.density_kg_m3*air.speed_m_s/(pi*path.exit_m)
        c, s = np.cos(k*distance), np.sin(k*distance)
        pressure = (a*c+b*s)/radius
        flow = (k*(b*c-a*s)-slope*pressure)*pi*radius/(1j*tau*f*air.density_kg_m3)
        return pressure, flow

    def stepped(self, sections: tuple[Cylinder, ...], air: AirProperties, hz, load,
                *, record=False):
        f = np.asarray(hz, float)
        require(len(sections) and np.all(f > 0) and np.isfinite(f).all()
                and np.isfinite(load).all(), 'Invalid stepped path')
        k = tau*f/air.speed_m_s
        p, q = np.broadcast_arrays(np.asarray(load, complex), np.ones_like(f, complex))
        samples = [p]
        for tube in reversed(sections):
            z = air.speed_m_s*air.density_kg_m3/(pi*tube.radius_m**2)
            c, s = np.cos(k*tube.length_m), 1j*np.sin(k*tube.length_m)
            p, q = c*p+s*q*z, c*q+s*p/z
            if record:
                samples.append(p)
        return (np.stack(samples) if record else p), q

    def chimney_mass(self, tube: Cylinder, air: AirProperties):
        return air.density_kg_m3*tube.length_m/(pi*tube.radius_m**2)

    def inlet_flow(self, path: Frustum, air: AirProperties, hz, *, volume_m3=0., extra_m=0.):
        require(volume_m3 >= 0 and extra_m >= 0, 'Negative mouthpiece dimension')
        pressure, flow = self.field(path, air, hz, path.length_m, 0.)
        flow += 1j*tau*hz*volume_m3*pressure/(air.density_kg_m3*air.speed_m_s**2)
        angle = tau*hz*extra_m/air.speed_m_s
        return flow*np.cos(angle)+1j*np.sin(angle)*pressure*pi*path.entrance_m**2/(
            air.speed_m_s*air.density_kg_m3)


class FilterDelay:
    def seconds(self, frequency_hz: float, corner_hz: float, rate_hz: int) -> float:
        require(0 < frequency_hz < rate_hz/2 and 0 < corner_hz < rate_hz/2,
                'Expected frequencies below Nyquist')
        a = exp(-tau*corner_hz/rate_hz)
        w = tau*frequency_hz/rate_hz
        return atan2(a*sin(w), 1-a*cos(w))/(tau*frequency_hz)


@dataclass(frozen=True)
class MembraneLink:
    stiffness: float
    reciprocal: bool

    def __post_init__(self):
        require(np.isfinite(self.stiffness) and self.stiffness >= 0 and type(self.reciprocal) is bool,
                'Invalid membrane link')

    def matrix(self, drive):
        k = self.stiffness
        reaction = k if self.reciprocal else 0.
        return np.array([[0., 1., 0., 0.], [-1-reaction, drive-.4, reaction, 0.],
                         [0., 0., 0., 1.], [k, 0., -4-k, -.3]])


class MembraneMotion:
    """Two displacement coordinates in units of the free bore period divided by 2π."""
    def threshold(self, link: MembraneLink):
        return brentq(lambda b: np.linalg.eigvals(link.matrix(b)).real.max(), 0., 1.)

    def displacement(self, link: MembraneLink, drive: float, seed: float, times):
        matrix = link.matrix(drive)
        t = np.asarray(times, float)
        require(np.isfinite([drive, seed]).all() and t.ndim == 1 and t.size > 1 and t[0] >= 0
                and np.isfinite(t).all() and np.all(np.diff(t) > 0), 'Invalid drive or time grid')

        def derivative(_, state):
            change = matrix @ state
            change[1] -= state[0]**2*state[1]
            change[3] -= .5*state[2]**2
            return change

        trace = solve_ivp(derivative, (0, t[-1]), (seed, 0., 0., 0.), t_eval=t,
                          method='DOP853', rtol=1e-10, atol=1e-13)
        require(trace.success, 'Unresolved membrane motion')
        return trace.y[[0, 2]]


class DuctConfig(Config):
    def get_duct_field_class(self): return DuctField
    def get_filter_delay_class(self): return FilterDelay
    def get_membrane_motion_class(self): return MembraneMotion

    def configure(self):
        super().configure()
        self.register(DuctField, self.get_duct_field_class(), singleton=True)
        self.register(FilterDelay, self.get_filter_delay_class(), singleton=True)
        self.register(MembraneMotion, self.get_membrane_motion_class(), singleton=True)
