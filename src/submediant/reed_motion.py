"""Inward reeds with quasi-static and moving apertures.

Scale pressure by free closure pressure, displacement by resting gap, time by
inverse angular frequency. The lay gains one free-reed stiffness in total.
"""
from dataclasses import dataclass
from math import isfinite, sqrt, tau
from typing import Callable

import numpy as np
from pyiv import Config
from scipy.integrate import odeint

from .component_model import require


@dataclass(frozen=True)
class ReedDrive:
    quality: float
    gain: float
    smoothing: float
    bypass: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in (self.quality, self.gain, self.smoothing))
                and isfinite(self.bypass) and self.bypass >= 0, "Invalid reed drive")


class ProgressiveLay:
    """Uniform engagement from 70% to full closure. The stop carries excess load."""
    def gap(self, drop: float) -> float:
        if drop <= .70:
            return 1.-drop
        if drop >= 1.15:
            return 0.
        # Invert d = x + (x-.70)^2/.60 for the displacement x.
        return max(0., 1.-(.40+sqrt(.09+.60*(drop-.70))))

    def reaction(self, drop: float) -> float:
        return max(0., drop-1.15)


class ReedResonator:
    def __init__(self, lay: ProgressiveLay):
        self.lay = lay

    def flow(self, drive: ReedDrive, drop: float) -> float:
        return (drive.gain*(self.lay.gap(drop)+drive.bypass)*drop /
                (drop*drop+drive.smoothing**2)**.25)

    def sustain(self, drive: ReedDrive, state: tuple[float, float], mouth: float,
                periods: int, resolution: int, tolerance: float | None = None):
        """Return final (pressure, integral) and pressure samples excluding initial state.

        Use uniform RK4 steps or request adaptive LSODA with an error tolerance.
        """
        require(len(state) == 2 and all(map(isfinite, (*state, mouth)))
                and type(periods) is int and periods > 0
                and type(resolution) is int and resolution > 0, "Invalid reed plateau")

        def rate(p, q):
            return self.flow(drive, mouth-p)-q-p/drive.quality

        frames = periods*resolution
        if tolerance is not None:
            require(isfinite(tolerance) and tolerance > 0, "Invalid reed tolerance")
            times = np.linspace(0., periods*tau, frames+1)
            states, info = odeint(lambda x, t: (rate(float(x[0]), x[1]), x[0]),
                                  state, times, atol=tolerance, rtol=tolerance,
                                  hmax=tau/24, full_output=True)
            require(info["message"] == "Integration successful." and np.isfinite(states).all(),
                    "Unresolved reed motion")
            return tuple(map(float, states[-1])), states[1:, 0]

        h = tau/resolution
        p, q = state
        pressure = np.empty(frames)
        for i in range(frames):
            a = rate(p, q)
            pb = p+h*a/2
            b = rate(pb, q+h*p/2)
            pc = p+h*b/2
            c = rate(pc, q+h*pb/2)
            pd = p+h*c
            d = rate(pd, q+h*pc)
            q += h*(p+2*pb+2*pc+pd)/6
            p += h*(a+2*b+2*c+d)/6
            pressure[i] = p
        require(np.isfinite(pressure).all() and isfinite(q), "Unresolved reed motion")
        return (p, q), pressure


class ContactImpulse:
    def integrate(self, excess: Callable[[float], float], duration: float, slope_bound: float,
                  cells: int, subdivisions: int) -> float:
        """Integrate positive load, skipping cells whose slope bound excludes contact."""
        require(isfinite(duration) and duration > 0 and isfinite(slope_bound) and slope_bound >= 0
                and type(cells) is int and cells > 0 and type(subdivisions) is int
                and subdivisions > 0, "Invalid contact grid")
        width = duration/cells
        h = width/subdivisions
        total = 0.
        for i in range(cells):
            midpoint = excess((i+.5)*width)
            require(isfinite(midpoint), "Invalid contact load")
            if midpoint + slope_bound*width/2 <= 0:
                continue
            for j in range(i*subdivisions, (i+1)*subdivisions):
                load = excess((j+.5)*h)
                require(isfinite(load), "Invalid contact load")
                total += max(0., load)
        return h*total


@dataclass(frozen=True)
class ReedInlet:
    """Aperture dynamics in units of resting gap and first-mode angular time."""
    drive: ReedDrive
    resonance: float
    damping: float
    swept: float
    upper_loss: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in (self.resonance, self.damping, self.upper_loss))
                and isfinite(self.swept) and self.swept >= 0, 'Invalid reed inlet')


@dataclass(frozen=True)
class InletTrace:
    pressure: np.ndarray
    gap: np.ndarray
    velocity: np.ndarray
    flow: np.ndarray
    output: np.ndarray


class TonguedReed:
    """Two odd bore modes sharing slit and displacement flow. Each run starts clamped."""
    def respond(self, inlet: ReedInlet, mouth, resolution: int, release: int,
                gain=None) -> InletTrace:
        supply = np.asarray(mouth, dtype=float)
        level = np.ones_like(supply) if gain is None else np.asarray(gain, dtype=float)
        require(supply.ndim == 1 and supply.size and np.isfinite(supply).all()
                and level.shape == supply.shape and np.isfinite(level).all()
                and type(release) is int and 0 <= release <= len(supply)
                and type(resolution) is int and resolution > 2*max(3, inlet.resonance),
                'Invalid articulation or resolution')
        drive = inlet.drive
        k, loss = inlet.resonance**2, 2*inlet.resonance*inlet.damping
        smoothing = drive.smoothing**2

        def flow(x, v, drop):
            slit = drive.gain*(max(0., x)+drive.bypass)*drop/(drop*drop+smoothing)**.25
            return slit-inlet.swept*v

        def rate(state, mouth):
            x, v, p, q, r, s = state
            drop = mouth-(p+r)
            u = flow(x, v, drop)
            return (v, k*(1.-drop-x)-loss*v, u-q-p/drive.quality, p,
                    u-3*s-inlet.upper_loss*r, 3*r)

        h = tau/resolution
        state = (0.,)*6
        pressure, gap, velocity, current = np.zeros((4, len(supply)))
        controls = supply.tolist()
        for i in range(release, len(controls)):
            x, v, p, q, r, s = state
            start = controls[i]
            pressure[i], gap[i], velocity[i] = p+r, max(x, 0.), v
            current[i] = flow(x, v, start-(p+r))
            if i == len(controls)-1:
                break
            end = controls[i+1]
            mid = (start+end)/2
            a = rate(state, start)
            b = rate(tuple(y+h*d/2 for y, d in zip(state, a)), mid)
            c = rate(tuple(y+h*d/2 for y, d in zip(state, b)), mid)
            d = rate(tuple(y+h*j for y, j in zip(state, c)), end)
            state = tuple(y+h*(i1+2*(i2+i3)+i4)/6
                          for y, i1, i2, i3, i4 in zip(state, a, b, c, d))
        output = level*pressure
        require(np.isfinite([pressure, gap, velocity, current, output]).all(), 'Unstable reed')
        return InletTrace(pressure, gap, velocity, current, output)


@dataclass(frozen=True)
class BladeImpact:
    impulse_ns: float
    rebound_m_s: float
    dissipated_j: float
    duration_s: float


class BladeContact:
    """Hunt–Crossley compression with a linear spring and no tensile branch."""
    def collide(self, reduced_kg: float, stiffness_n_m: float, damping_s_m: float,
                speed_m_s: float, step_s: float) -> BladeImpact:
        require(all(isfinite(x) and x > 0 for x in
                    (reduced_kg, stiffness_n_m, speed_m_s, step_s))
                and isfinite(damping_s_m) and 0 <= damping_s_m*speed_m_s < 1
                and step_s*sqrt(stiffness_n_m/reduced_kg) < .25, 'Invalid collision')

        def derivative(state):
            x, v, _, _ = state
            # Extend the compressive ODE smoothly only for locating the separation root.
            elastic = stiffness_n_m*x
            force = elastic*(1+damping_s_m*v)
            return np.array([v, -force/reduced_kg, force, elastic*damping_s_m*v*v])

        def advance(state, h):
            a = derivative(state)
            b = derivative(state+.5*h*a)
            c = derivative(state+.5*h*b)
            d = derivative(state+h*c)
            return state+h*(a+2*(b+c)+d)/6

        time = 0.
        state = np.array([0., speed_m_s, 0., 0.])
        for _ in range(100000):
            trial = advance(state, step_s)
            if trial[0] <= 0:
                lo, hi = 0., step_s
                for _ in range(45):
                    h = (lo+hi)/2
                    if advance(state, h)[0] > 0:
                        lo = h
                    else:
                        hi = h
                _, velocity, impulse, loss = advance(state, lo)
                require(-speed_m_s <= velocity < 0 and impulse > 0 and loss >= 0,
                        'Nonphysical separation')
                return BladeImpact(float(impulse), float(-velocity), float(loss), time+lo)
            require(trial[2] >= state[2], 'Tensile blade impulse')
            time += step_s
            state = trial
        raise ValueError('Unresolved separation')


@dataclass(frozen=True)
class BladeEstimate:
    rest_m: float
    swept_m2: float
    residual_m3_s: float


class BladeFlow:
    """Identify an always-open ideal slit under positive pressure and known tip motion."""
    def estimate(self, motion_m, speed_m_s, drop_pa, net_m3_s, *, width_m, density):
        motion, speed, drop, net = (np.asarray(v, float) for v in
                                    (motion_m, speed_m_s, drop_pa, net_m3_s))
        require(motion.ndim == 1 and motion.size >= 3
                and all(v.shape == motion.shape and np.isfinite(v).all()
                        for v in (motion, speed, drop, net))
                and 0 < width_m < np.inf and 0 < density < np.inf
                and (drop > 0).all(), 'Invalid slit observations')
        flux = width_m*np.sqrt(2*drop/density)
        matrix = np.column_stack((flux, -speed))
        scale = np.linalg.norm(matrix, axis=0)
        require(np.all(scale > 0), 'Missing blade motion')
        target = net-motion*flux
        fit, _, rank, _ = np.linalg.lstsq(matrix/scale, target, rcond=1e-8)
        gap, area = fit/scale
        require(rank == 2 and gap > 0 and np.min(gap+motion) > 0 and area > 0,
                'Unresolved gap or swept area')
        residual = np.sqrt(np.mean((matrix@(fit/scale)-target)**2))
        return BladeEstimate(float(gap), float(area), float(residual))


class ReedMotionConfig(Config):
    def get_blade_flow_class(self): return BladeFlow
    def get_progressive_lay_class(self): return ProgressiveLay
    def get_reed_resonator_class(self): return ReedResonator
    def get_contact_impulse_class(self): return ContactImpulse

    def get_blade_contact_class(self): return BladeContact
    def get_tongued_reed_class(self): return TonguedReed

    def configure(self):
        super().configure()
        self.register(BladeFlow, self.get_blade_flow_class(), singleton=True)
        self.register(ProgressiveLay, self.get_progressive_lay_class(), singleton=True)
        self.register(ReedResonator, self.get_reed_resonator_class(), singleton=True)
        self.register(ContactImpulse, self.get_contact_impulse_class(), singleton=True)
        self.register(BladeContact, self.get_blade_contact_class(), singleton=True)
        self.register(TonguedReed, self.get_tongued_reed_class(), singleton=True)
