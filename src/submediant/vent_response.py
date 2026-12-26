"""Reference-only bore components for isolated pressure and grid studies."""
from collections import deque
from dataclasses import dataclass
from math import exp, pi, sqrt

import numpy as np
from pyiv import Config

from .component_model import integer, number, require


class SlideLoop:
    """Two-port piston with a sealed, lossy bidirectional side loop."""

    def scatter(self, incident, stroke, cells: int, gain: float, memory: float, *, clear=False):
        integer(cells, 1, 48000, 'loop length')
        number(gain, 0., 1., 'cell gain')
        number(memory, 0., 1., 'cell memory')
        positions = np.asarray(stroke, dtype=float)
        ports = np.asarray(incident, dtype=float)
        require(positions.ndim == 1 and ports.shape == (len(positions), 2)
                and np.isfinite(ports).all() and np.all((positions >= 0) & (positions <= 1)),
                'Expected two incident waves and one bounded stroke per tick')
        # Columns run in opposite physical directions, both indexed by travel.
        line = np.zeros((cells, 2))
        outgoing = np.empty_like(ports)
        for i, reflect in enumerate(np.sin(pi*positions)**2):
            returned = line[-1, ::-1]
            engaged = positions[i] >= .5
            target = returned if engaged else ports[i, ::-1]
            outgoing[i] = ports[i]+(1-reflect)*(target-ports[i])
            if clear and not engaged:
                line.fill(0.)
                continue
            incoming = returned+(1-reflect)*(ports[i]-returned) if engaged else returned.copy()
            line[1:] = gain*((1-memory)*line[:-1]+memory*line[1:])
            line[0] = gain*((1-memory)*incoming+memory*line[0])
        return outgoing


class StaggeredProbe:
    """Read simultaneous fields with velocity half a cell right of pressure."""

    def sample(self, pressure, velocity, cells):
        p, v, x = (np.asarray(values, dtype=float) for values in (pressure, velocity, cells))
        require(p.ndim == v.ndim == x.ndim == 1 and len(p) == len(v)+1 and len(v) > 0
                and np.isfinite(p).all() and np.isfinite(v).all()
                and np.all((x >= .5) & (x <= len(v)-.5)), 'Outside staggered field')
        return np.interp(x, np.arange(len(p)), p), np.interp(x-.5, np.arange(len(v)), v)


@dataclass(frozen=True)
class RegisterPipe:
    length_m: float
    radius_m: float
    position_m: float
    hole_m: float
    chimney_m: float

    def __post_init__(self):
        number(self.length_m, .1, 10., 'length')
        number(self.radius_m, .001, .1, 'radius')
        number(self.position_m, .01, self.length_m-.01, 'branch position')
        number(self.hole_m, .0001, self.radius_m, 'branch radius')
        number(self.chimney_m, .001, .2, 'chimney height')


class RegisterResponse:
    """Kirchhoff line propagation and a passive lumped branch in SI units."""

    speed = 343.37
    density = 1.205
    boundary = sqrt(15e-6)*(1+.402/sqrt(.708))

    def shunt(self, shape: RegisterPipe, hz, opening):
        number(opening, 0., 1., 'opening')
        omega = np.asarray(hz, dtype=float)*(2*pi)
        require(omega.ndim == 1 and np.all(np.isfinite(omega) & (omega > 0)), 'Invalid frequency')
        area = pi*shape.hole_m**2
        compliance = area*shape.chimney_m/(self.speed**2*self.density)
        # Pressure continuous, branch flow drawn from the upstream side.
        height = shape.chimney_m+(1.5+.61*sqrt(opening))*shape.hole_m
        inertia = self.density*height/area
        admittance = 1j*((1-opening)*omega*compliance-opening**2/(omega*inertia))
        matrix = np.broadcast_to(np.eye(2, dtype=complex), (len(omega), 2, 2)).copy()
        matrix[:, 1, 0] = admittance
        return matrix

    def impedance(self, shape: RegisterPipe, hz, opening=None):
        branch = self.shunt(shape, hz, 0. if opening is None else opening)
        omega = np.asarray(hz)*(2*pi)
        k = (omega+(1-1j)*np.sqrt(omega/2)*self.boundary/shape.radius_m)/self.speed
        z = self.density*omega/(pi*shape.radius_m**2*k)
        # Open-end length correction. Transform loads via round-trip reflectance.
        def upstream(load, distance):
            reflection = (load-z)/(load+z)*np.exp(-2j*k*distance)
            return z*(1+reflection)/(1-reflection)

        load = upstream(0., shape.length_m-shape.position_m+.613*shape.radius_m)
        if opening is not None:
            load = 1/(1/load+branch[:, 1, 0])
        return upstream(load, shape.position_m)

    def blow(self, shape: RegisterPipe, pressure_pa, lip_hz, opening, frames, rate=48000):
        """Outward spring lip and two round-trip lines with a vent flow state."""
        number(pressure_pa, 0., 15000., 'mouth pressure')
        number(lip_hz, 20., 500., 'lip frequency')
        number(opening, 0., 1., 'opening')
        integer(frames, 1, 480000, 'duration')
        integer(rate, 16000, 192000, 'sample rate')
        z = self.density*self.speed/(pi*shape.radius_m**2)
        lag = (1+self.boundary/(2*sqrt(pi*150)*shape.radius_m))*rate/self.speed
        loss = sqrt(pi*250)*self.boundary/(shape.radius_m*self.speed)
        near, far = shape.position_m, shape.length_m-shape.position_m+.61*shape.radius_m
        short = deque([0.]*max(1, round(2*lag*near)))
        long = deque([0.]*max(1, round(2*lag*far)))
        g, h = exp(-2*near*loss), exp(-2*far*loss)
        vent = self.speed*opening*(shape.hole_m/shape.radius_m)**2
        mix = 1-exp(-vent/(2*rate*(shape.chimney_m+1.5*shape.hole_m)))
        step = 2*pi*lip_hz/rate
        displacement = velocity = flow = previous = ac = 0.
        out = np.empty(frames)
        for i in range(frames):
            a, b = short.popleft(), long.popleft()
            flow += mix*(a+b-flow)
            to_lip, to_bell = b-flow, a-flow
            long.append(-h*to_bell)
            # Solve Bernoulli flow against the returning line characteristic.
            back = sqrt(g)*to_lip
            delta = pressure_pa-2*back
            area = .012*.0003*max(0., min(3., 1+displacement))
            scale = z*area
            drop = 2*scale*delta/(scale+sqrt(scale**2+2*self.density*abs(delta))) if area else 0.
            velocity += step*((delta-drop)/12000-displacement-velocity/15)
            displacement += step*velocity
            short.append(sqrt(g)*(back+drop))
            ac = .995*ac+to_bell-previous
            previous = to_bell
            out[i] = ac
        return out


class VentConfig(Config):
    def get_slide_loop_class(self): return SlideLoop
    def get_staggered_probe_class(self): return StaggeredProbe
    def get_register_response_class(self): return RegisterResponse

    def configure(self):
        super().configure()
        self.register(SlideLoop, self.get_slide_loop_class(), singleton=True)
        self.register(StaggeredProbe, self.get_staggered_probe_class(), singleton=True)
        self.register(RegisterResponse, self.get_register_response_class(), singleton=True)
