"""Unilateral hammer motion against moving ports and distributed string modes."""
from dataclasses import dataclass
from math import exp, isfinite

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class FeltLaw:
    mass_kg: float
    stiffness: float
    exponent: float
    rate_s: float = 0.

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in (self.mass_kg, self.stiffness))
                and isfinite(self.exponent) and self.exponent >= 1
                and isfinite(self.rate_s) and self.rate_s >= 0, 'Invalid hammer mechanics')

    def force(self, depth_m, closing_m_s, mobility):
        if depth_m <= 0:
            return 0.
        slope = self.stiffness*depth_m**(self.exponent-1)
        dashpot = slope*self.exponent*self.rate_s
        # Eliminate port velocity from the derivative of powered compression.
        return max(0., (slope*depth_m+dashpot*closing_m_s)/(1+dashpot*mobility))


@dataclass(frozen=True)
class ContactTrace:
    force_n: np.ndarray
    compression_m: np.ndarray
    departures: int


@dataclass(frozen=True)
class FixedStringPoint:
    """Transverse drive on an ideal lossless string with two fixed ends."""

    length_m: float
    position_m: float
    wave_speed_m_s: float
    density_kg_m: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in
                    (self.length_m, self.position_m, self.wave_speed_m_s, self.density_kg_m))
                and self.position_m < self.length_m, 'Invalid string point')

    @property
    def mobility(self):
        """Instantaneous velocity per newton into two traveling waves."""
        return 1 / (2 * self.density_kg_m * self.wave_speed_m_s)

    def echoes(self, rate_hz, frames):
        """Signed returns in frames, excluding the direct force response."""
        require(type(rate_hz) is int and rate_hz > 0 and type(frames) is int and frames > 0,
                'Invalid contact clock')
        scale = 2 * rate_hz / self.wave_speed_m_s
        period = self.length_m * scale
        left = self.position_m * scale
        right = (self.length_m - self.position_m) * scale
        require(min(left, right) >= 1, 'Unresolved first reflection')
        for n in range(1 + int(frames / period)):
            for delay, sign in ((left, -1), (right, -1), (period, 2)):
                lag = n * period + delay
                if lag < frames:
                    yield lag, sign


class MovingPort:
    """Evaluate a free hammer with prescribed arrivals and local wire mobility."""
    def returns(self, point: FixedStringPoint, force_n, rate_hz: int):
        """Velocity arriving at the contact, with a final boundary sample.

        Shift the original force for each image to avoid compounding
        interpolation loss. The local mobility belongs in trace exactly once.
        """
        force = np.asarray(force_n, float)
        require(force.ndim == 1 and force.size and np.isfinite(force).all(),
                'Invalid string force')
        incident = np.zeros(force.size + 1)
        for lag, sign in point.echoes(rate_hz, len(incident)):
            start = int(lag)
            weight = lag - start
            length = len(incident) - start
            incident[start:] += sign * (1 - weight) * force[:length]
            if weight:
                incident[start+1:] += sign * weight * force[:length-1]
        return point.mobility * incident

    def trace(self, law: FeltLaw, speed_m_s: float, incident_m_s, rate_hz: int, *,
              mobility: float, escape_s: float | None = None,
              impact_limit: int | None = None, substeps=1) -> ContactTrace:
        incoming = np.asarray(incident_m_s, dtype=float)
        require(incoming.ndim == 1 and len(incoming) > 1 and np.isfinite(incoming).all()
                and isfinite(speed_m_s) and isfinite(mobility) and mobility >= 0
                and type(rate_hz) is int and rate_hz > 0
                and type(substeps) is int and substeps > 0
                and (escape_s is None or isfinite(escape_s) and escape_s >= 0)
                and (impact_limit is None or type(impact_limit) is int and impact_limit >= 1),
                'Invalid port drive')
        dt = 1/(rate_hz*substeps)
        delay = None if escape_s is None else round(escape_s*rate_hz)
        depth, velocity = 0., speed_m_s
        active = False
        departures = quiet = 0
        forces = np.zeros(len(incoming)-1)
        depths = np.zeros(len(incoming))
        for i, (left, right) in enumerate(zip(incoming, incoming[1:])):
            step = (right-left)/substeps
            for j in range(substeps):
                arrival = left+j*step
                if active and depth < 0:
                    departures += 1
                    active = False
                    if departures == impact_limit:
                        return ContactTrace(forces, depths, departures)
                if depth > 0:
                    active = True
                force = law.force(depth, velocity-arrival, mobility)
                # Midpoint state under the linearly interpolated incoming wave.
                half = velocity-.5*dt*force/law.mass_kg
                center = depth+.5*dt*(velocity-arrival-mobility*force)
                middle = law.force(center, half-arrival-.5*step, mobility)
                depth += dt*(half-arrival-.5*step-mobility*middle)
                velocity -= dt*middle/law.mass_kg
            forces[i], depths[i+1] = force, depth
            quiet = quiet+1 if force == 0. else 0
            if delay is not None and quiet > delay:
                break
        return ContactTrace(forces, depths, departures)


@dataclass(frozen=True)
class WirePatch:
    mode_hz: tuple[float, ...]
    modal_mass_kg: float
    center: float
    width: float

    def __post_init__(self):
        require(type(self.mode_hz) is tuple and self.mode_hz
                and all(isfinite(f) and f > 0 for f in self.mode_hz)
                and isfinite(self.modal_mass_kg) and self.modal_mass_kg > 0
                and 0 <= self.width <= 1 and self.width/2 <= self.center <= 1-self.width/2,
                'Invalid string patch')

    def weights(self):
        """Exact mean of each sine shape over a fractional speaking length."""
        order = np.arange(1, len(self.mode_hz)+1)
        return np.sin(np.pi*self.center*order)*np.sinc(.5*self.width*order)


@dataclass(frozen=True)
class PatchRelease:
    velocity_m_s: float
    energy_j: np.ndarray
    loop_j: float
    elapsed_s: float


class PatchImpact:
    """First separation with an exponential memory of powered compression."""
    def release(self, law: FeltLaw, wire: WirePatch, speed_m_s: float, rate_hz: int,
                duration_s: float, *, strength: float, relaxation_s: float) -> PatchRelease:
        require(law.rate_s == 0 and type(rate_hz) is int and rate_hz > 2*max(wire.mode_hz)
                and all(isfinite(x) and x > 0 for x in (speed_m_s, duration_s, relaxation_s))
                and isfinite(strength) and strength >= 0, 'Invalid relaxing hammer')
        weights = wire.weights()
        omega = np.asarray(wire.mode_hz)*2*np.pi
        dt = 1/rate_hz
        # Advance each free mode exactly between half impulse kicks.
        c, s = np.cos(omega*dt), np.sin(omega*dt)
        stiffness = weights*(dt*.5/wire.modal_mass_kg)
        decay = exp(-dt/relaxation_s)
        y, u = np.zeros_like(weights), np.zeros_like(weights)
        position = memory = force = depth = loop = 0.
        v = speed_m_s
        for i in range(round(duration_s*rate_hz)):
            v -= .5*dt*force/law.mass_kg
            u += stiffness*force
            position += dt*v
            y, u = c*y+s*u, c*u-s*y  # y is displacement scaled by omega
            current = position-weights@(y/omega)
            powered = max(current, 0.)**law.exponent
            memory = decay*memory+(1-decay)*.5*(powered+depth**law.exponent)
            load = law.stiffness*max(0., powered+strength*(powered-memory))
            loop += .5*(force+load)*(current-depth)
            u += stiffness*load
            v -= .5*dt*load/law.mass_kg
            if current <= 0.:
                energy = .5*wire.modal_mass_kg*(y*y+u*u)
                return PatchRelease(v, energy, float(loop), (i+1)*dt)
            force, depth = load, current
        raise ValueError('Hammer still in contact at end of interval')


class FeltContactConfig(Config):
    def get_moving_port_class(self): return MovingPort
    def get_patch_impact_class(self): return PatchImpact

    def configure(self):
        super().configure()
        self.register(MovingPort, self.get_moving_port_class(), singleton=True)
        self.register(PatchImpact, self.get_patch_impact_class(), singleton=True)
