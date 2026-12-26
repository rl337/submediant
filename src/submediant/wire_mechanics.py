"""Linear wire segments, bending loss and one moving axial support.

Core mass and bending diameter are distinct as discussed in Resonant Grand
(1f0ba8f), open_grand (f1e77c0) and unsampled-piano (e1d7886).
"""
from dataclasses import dataclass
from math import cos, exp, isfinite, pi, sin, sqrt, tau

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import require
from .piano_string_scale import PianoStringScale, PianoWire


@dataclass(frozen=True)
class WireSegment:
    length_m: float
    density_kg_m: float
    rigidity_nm2: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in
                    (self.length_m, self.density_kg_m, self.rigidity_nm2)), "Invalid wire segment")

    def tension(self, hz: float):
        require(isfinite(hz) and hz > 0, "Invalid tuning")
        return self.density_kg_m*(2*self.length_m*hz)**2 - self.rigidity_nm2*(pi/self.length_m)**2

    def field(self, tension, omega, x):
        """Displacement, slope, moment and signed transverse force at x."""
        length, mass, rigidity = self.length_m, self.density_kg_m, self.rigidity_nm2
        load = mass*omega**2
        k = sqrt(2*load/(tension+sqrt(tension**2+4*rigidity*load)))
        q = sqrt(k*k+tension/rigidity)
        y = np.array([sin(k*x), cos(k*x), exp(-q*x), exp(q*(x-length))])
        slope = np.array([k*y[1], -k*y[0], -q*y[2], q*y[3]])
        second = np.array([-k*k, -k*k, q*q, q*q])
        return np.array([y, slope, rigidity*second*y, (tension-rigidity*second)*slope])


@dataclass(frozen=True)
class DrivenWire:
    tension_n: float
    mass_kg: float
    joins: np.ndarray
    reaction_n: float


class WireMechanics:
    def audit(self, wire: PianoWire, hz: float, diameter_m: float, density_kg_m3: float,
              weighed_kg_m: float, modulus_pa: float) -> tuple[float, float]:
        """Relative disagreement with independent line mass and reported tension."""
        require(all(isfinite(v) and v > 0 for v in (diameter_m, density_kg_m3, modulus_pa)),
                "Invalid wire measurements")
        rigidity = modulus_pa*pi*wire.core_diameter_m**4/64
        section = WireSegment(wire.speaking_length_m, weighed_kg_m, rigidity)
        return (abs(density_kg_m3*pi*diameter_m**2/4/weighed_kg_m-1),
                abs(section.tension(hz)/wire.tension_n-1))

    def partials(self, wire: PianoWire, hz: float, count: int, loss_tangent: float):
        require(0 < hz < np.inf and type(count) is int and count > 0 and isfinite(loss_tangent) and loss_tangent >= 0,
                "Invalid partial count or material loss")
        neighbour = PianoWire(wire.pitch+1 if wire.pitch < 125 else wire.pitch-1,
                              wire.speaking_length_m, wire.tension_n, wire.core_diameter_m)
        scale = PianoStringScale(tuple(sorted((wire, neighbour), key=lambda w: w.pitch)), False)
        _, _, b, mass = scale.properties(wire.pitch, hz)
        n = np.arange(1, count+1)
        bend = b*n**2
        frequencies = np.array([hz*j*sqrt((1+b*j*j)/(1+b)) for j in range(1, count+1)])
        return frequencies, pi*frequencies*loss_tangent*bend/(1+bend), mass

    @staticmethod
    def _system(sections, tension, omega):
        ends = [(s.field(tension, omega, 0.), s.field(tension, omega, s.length_m)) for s in sections]
        matrix = np.zeros((4*len(ends), 4*len(ends)))
        matrix[:2, :4] = ends[0][0][[0, 2]]
        matrix[-2:, -4:] = ends[-1][1][[0, 2]]
        for i in range(len(ends)-1):
            matrix[2+4*i:6+4*i, 4*i:8+4*i] = np.hstack((ends[i][1], -ends[i+1][0]))
        return matrix, ends

    def tune(self, sections: tuple[WireSegment, ...], hz: float, bracket_n: tuple[float, float]):
        require(sections and 0 < bracket_n[0] < bracket_n[1] and isfinite(hz) and hz > 0,
                "Expected a positive tension bracket and frequency")
        return brentq(lambda t: np.linalg.det(self._system(sections, t, tau*hz)[0]), *bracket_n)

    def drive(self, sections: tuple[WireSegment, ...], tension_n: float, hz: float, left_m: float):
        require(sections and isfinite(left_m) and 0 < tension_n < np.inf and 0 < hz < np.inf,
                "Invalid driven wire")
        matrix, ends = self._system(sections, tension_n, tau*hz)
        load = np.zeros(len(matrix))
        load[0] = left_m
        coefficients = np.linalg.solve(matrix, load).reshape(-1, 4)
        joins = [(ends[i][1] @ coefficients[i], ends[i+1][0] @ coefficients[i+1])
                 for i in range(len(ends)-1)]
        return DrivenWire(tension_n, sum(s.length_m*s.density_kg_m for s in sections),
                          np.asarray(joins).reshape(-1, 2, 4), ends[-1][1][3] @ coefficients[-1])

    def axial(self, mass_kg: float, hz: float, length_m: float, spring_n_m: float, support_kg: float,
              speed_m_s: float, rate_hz: float, frames: int, substeps: int):
        return self.axial_motion(mass_kg, hz, length_m, spring_n_m, support_kg,
                                 speed_m_s, rate_hz, frames, substeps)[1:]

    def axial_motion(self, mass_kg: float, hz: float, length_m: float, spring_n_m: float, support_kg: float,
              speed_m_s: float, rate_hz: float, frames: int, substeps: int):
        """Integrate wire and support momenta with a quadratic change in length."""
        require(all(0 < x < np.inf for x in (mass_kg, hz, length_m, spring_n_m, support_kg, rate_hz))
                and isfinite(speed_m_s) and type(frames) is int and frames > 0
                and type(substeps) is int and substeps > 0, "Invalid support or integration clock")
        shortening = pi**2/(4*length_m)
        omega = tau*hz

        def flow(state):
            q, momentum, z, support_momentum = state
            reaction = spring_n_m*(z+shortening*q*q)
            return np.array([momentum/mass_kg, -q*(mass_kg*omega**2+2*shortening*reaction),
                             support_momentum/support_kg, -reaction])

        state = np.array([0., mass_kg*speed_m_s, 0., 0.])
        step = 1/(rate_hz*substeps)
        samples = np.empty((4, frames))
        for i in range(frames):
            samples[:, i] = state
            for _ in range(substeps):
                a = flow(state)
                b = flow(state+step*a/2)
                c = flow(state+step*b/2)
                d = flow(state+step*c)
                state += step*(a+2*b+2*c+d)/6
        q, momentum, z, support_momentum = samples
        reaction = spring_n_m*(z+shortening*q*q)
        transverse = .5*(momentum**2/mass_kg+mass_kg*(omega*q)**2)
        axial = .5*(support_momentum**2/support_kg+reaction**2/spring_n_m)
        return q, reaction, transverse, axial


class WireConfig(Config):
    def get_wire_mechanics_class(self): return WireMechanics

    def configure(self):
        super().configure()
        self.register(WireMechanics, self.get_wire_mechanics_class(), singleton=True)
