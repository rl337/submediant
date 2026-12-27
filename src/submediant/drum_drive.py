"""Offline kick drive and transient work. See the Luthier2 drum study
for ChowKick, Pajupilli and PMS credit and numerical limits.
"""
from dataclasses import dataclass
from math import cos, isfinite, pi, sin, tau

import numpy as np
from pyiv import Config
from scipy.linalg import expm
from scipy.signal import lfilter

from .component_model import require
from .luthier_bridge import MechanicalSystem
from .percussion_transfer import DrumMode


class PulseResonator:
    """Stationary linear electronic kick, zero state. Frequency is before pitch linkage."""

    def render(self, pulse, hz: float, quality: float, conductance: float, rate: int):
        x = np.asarray(pulse, float)
        require(x.ndim == 1 and x.size and np.isfinite(x).all() and type(rate) is int
                and 0 < hz < rate/2 and 0 < quality < np.inf and 0 < conductance < np.inf,
                'Invalid electronic pulse or resonance')
        angle = tau*hz/rate
        width = sin(angle)/(2*quality)
        center = -2*cos(angle)
        gain = 1+conductance
        # ChowKick scales the stored response before feedback as well as output.
        trim = .999999
        b = .15*trim*np.array([1+width, center, 1-width])
        a = [gain+width*conductance, trim*gain*center, trim*(gain-width*conductance)]
        return lfilter(b, a, x)


@dataclass(frozen=True)
class HeadChamber:
    batter: DrumMode
    front: DrumMode
    beater_kg: float
    pedal_n_m: float
    pad_n_m: float
    air_n_m: float
    volume_m3: float
    loss_per_s: float

    def __post_init__(self):
        require(all(0 < x < np.inf for x in (self.beater_kg, self.pedal_n_m, self.pad_n_m,
                                              self.air_n_m, self.volume_m3))
                and 0 <= self.loss_per_s < np.inf, 'Invalid kick mechanics')


@dataclass(frozen=True)
class HeadTrace:
    pad_force_n: np.ndarray
    batter_m_s: np.ndarray
    front_m_s: np.ndarray


class PedalImpact:
    """Two piston modes, a leaking compression spring and a unilateral beater."""

    def strike(self, chamber: HeadChamber, speed_m_s: float, rest_m: float,
               vent_m2: float, pillow_per_s: float, rate: int, frames: int) -> HeadTrace:
        require(type(rate) is type(frames) is int and min(frames, rate) > 0
                and isfinite(rest_m) and 0 < speed_m_s < np.inf
                and 0 <= vent_m2 < np.inf and 0 <= pillow_per_s < np.inf, 'Invalid stroke')
        leak = 343*vent_m2/(4*chamber.volume_m3)
        batter = (tau*chamber.batter.hz)**2
        front = (tau*chamber.front.hz)**2
        loss = 2*chamber.loss_per_s

        def slope(state):
            b, u, v, x, y, z, force = state
            pad = chamber.pad_n_m*max(0., b-u)
            return np.array((x, y, z,
                             (chamber.pedal_n_m*(rest_m-b)-pad)/chamber.beater_kg,
                             (pad-force)/chamber.batter.mass_kg-batter*u-(loss+2*pillow_per_s)*y,
                             force/chamber.front.mass_kg-front*v-loss*z,
                             chamber.air_n_m*(y-z)-leak*force))

        state = np.array([0., 0., 0., speed_m_s, 0., 0., 0.])
        trace = np.empty((3, frames))
        dt = 1/rate
        for i in range(frames):
            trace[:, i] = chamber.pad_n_m*max(0., state[0]-state[1]), state[4], state[5]
            a = slope(state)
            b = slope(state+dt*a/2)
            c = slope(state+dt*b/2)
            d = slope(state+dt*c)
            state += dt*(a+2*b+2*c+d)/6
        require(np.isfinite(trace).all(), 'Unresolved head motion')
        return HeadTrace(*trace)


@dataclass(frozen=True)
class WorkExchange:
    delivered_j: float
    returned_j: float

    @property
    def net_j(self):
        return self.delivered_j - self.returned_j


class PortWork:
    """Work by port from synchronized observations or a simulated half-sine strike."""

    def exchange(self, force_n, velocity_m_s, rate_hz: int) -> tuple[WorkExchange, ...]:
        """Integrate piecewise linear power, splitting intervals at zero crossings.

        Rows are synchronous timestamps and columns are independent ports.
        Positive power enters the instrument. Both gross totals are unsigned.
        """
        f, v = (np.asarray(x, float) for x in (force_n, velocity_m_s))
        require(f.ndim == 2 and f.shape == v.shape and len(f) >= 2 and f.size
                and type(rate_hz) is int and rate_hz > 0, 'Invalid work channels or clock')
        with np.errstate(over='ignore', invalid='ignore'):
            power = f*v
        require(np.isfinite(power).all(), 'Nonfinite contact power')

        def integrate(samples):
            high = np.maximum(samples[1:], samples[:-1])
            low = np.minimum(samples[1:], samples[:-1])
            # A positive triangle spans high/(high-low) of a crossing interval.
            width = np.ones_like(high)
            np.divide(high, high-low, out=width, where=(low < 0) & (high > 0))
            return ((np.maximum(high, 0)*width + np.maximum(low, 0))*.5/rate_hz).sum(axis=0)

        totals = np.stack([integrate(power), integrate(-power)])
        require(np.isfinite(totals).all(), 'Unresolved work')
        return tuple(WorkExchange(float(a), float(b)) for a, b in totals.T)

    def strike(self, system: MechanicalSystem, impulses_ns, duration_s: float, steps: int):
        impulses = np.asarray(impulses_ns, float)
        n, ports = system.ports.shape
        require(impulses.shape == (ports,) and np.isfinite(impulses).all()
                and 0 < duration_s < np.inf and type(steps) is int and steps >= 4,
                'Invalid strike impulse or clock')
        # Augment the mechanical state with sin and cos of the force phase.
        omega = pi/duration_s
        peak = impulses*omega/2
        matrix = np.zeros((2*n+2, 2*n+2))
        matrix[:n, n:2*n] = np.eye(n)
        matrix[n:2*n, :-1] = np.linalg.solve(
            system.mass, np.column_stack((-system.stiffness, -system.damping, system.ports@peak)))
        matrix[-2, -1], matrix[-1, -2] = omega, -omega
        dt = duration_s/steps
        transition = expm(matrix*dt)
        state = np.zeros(2*n+2)
        state[-1] = 1.
        work = np.zeros(ports)
        # Endpoint powers vanish because the pulse starts and ends at zero.
        for _ in range(steps-1):
            state = transition@state
            work += state[-2]*(state[n:2*n]@system.ports)
        return dt*peak*work


class DrumDriveConfig(Config):
    def get_pulse_resonator_class(self): return PulseResonator
    def get_pedal_impact_class(self): return PedalImpact
    def get_port_work_class(self): return PortWork

    def configure(self):
        super().configure()
        self.register(PulseResonator, self.get_pulse_resonator_class(), singleton=True)
        self.register(PedalImpact, self.get_pedal_impact_class(), singleton=True)
        self.register(PortWork, self.get_port_work_class(), singleton=True)
