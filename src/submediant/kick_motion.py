"""Pedal-driven head motion. Pajupilli kick (066976b) motivated treating
the beater hold as a distinct part of the stroke.
"""
from dataclasses import dataclass
from math import ceil, isfinite, tau

from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class PedalStroke:
    """Prescribed footboard travel relative to first contact, in board coordinates."""
    ratio: float
    speed_m_s: float
    depth_m: float
    rest_m: float
    hold_s: float
    recovery_s: float
    drive_s: float

    def __post_init__(self):
        require(all(map(isfinite, vars(self).values())) and self.hold_s >= 0 and self.rest_m < 0
                and min(self.ratio, self.speed_m_s, self.depth_m, self.recovery_s, self.drive_s) > 0,
                "Invalid footboard motion")

    @property
    def bottom_s(self):
        return 2*self.depth_m/self.speed_m_s

    def tip_m(self, t: float) -> float:
        if t < self.bottom_s:
            board = self.speed_m_s*t*(1-t/(2*self.bottom_s))
        else:
            elapsed = max(0., t-self.bottom_s-self.hold_s)
            if elapsed <= self.recovery_s:
                u = elapsed/self.recovery_s
                board = self.depth_m + (self.rest_m-self.depth_m)*u*u*(3-2*u)
            else:
                u = (elapsed-self.recovery_s)/self.drive_s
                board = self.rest_m*(1-u*u)
        return board*self.ratio


@dataclass(frozen=True)
class KickHead:
    mass_kg: float
    frequency_hz: float
    decay_per_s: float
    pad_n_m: float

    def __post_init__(self):
        require(all(map(isfinite, vars(self).values())) and self.decay_per_s >= 0
                and min(self.mass_kg, self.frequency_hz, self.pad_n_m) > 0, "Invalid head or pad")


@dataclass(frozen=True)
class KickPair:
    separation_frame: int
    return_frame: int
    second_frame: int
    initial_speed_m_s: float
    head_speed_m_s: float
    head_energy_j: float


class KickMotion:
    """Follow a compressive pad from first impact to the next contact."""
    def solve(self, pedal: PedalStroke, head: KickHead, rate: int,
              snapshot_frame: int, frames: int) -> KickPair:
        require(0 <= snapshot_frame < frames and rate*pedal.bottom_s >= 2,
                "Unresolved first stroke or invalid snapshot")
        dt = 1/rate
        omega2 = (tau*head.frequency_hz)**2
        speed = (4*pedal.tip_m(dt)-pedal.tip_m(2*dt))/(2*dt)
        # A scheduled return can be an integer frame plus floating-point roundoff.
        returned = ceil(round((pedal.bottom_s+pedal.hold_s+pedal.recovery_s)*rate, 10))
        separation = None
        snapshot = None

        def acceleration(t, x, v):
            force = head.pad_n_m*max(0., pedal.tip_m(t)-x)
            return force/head.mass_kg-omega2*x-2*head.decay_per_s*v

        x = v = 0.
        for frame in range(frames):
            t = frame*dt
            if frame == snapshot_frame:
                snapshot = (v, .5*head.mass_kg*(v*v+omega2*x*x))
            if frame and separation is None and pedal.tip_m(t) <= x:
                separation = frame
            if separation is not None and pedal.tip_m(t) > x:
                require(frame > returned and snapshot is not None, "Premature second contact")
                return KickPair(separation, returned, frame, speed, *snapshot)

            # Re-evaluate the unilateral load at every Runge–Kutta stage.
            a = acceleration(t, x, v)
            vb = v+dt*a/2
            b = acceleration(t+dt/2, x+dt*v/2, vb)
            vc = v+dt*b/2
            c = acceleration(t+dt/2, x+dt*vb/2, vc)
            vd = v+dt*c
            d = acceleration(t+dt, x+dt*vc, vd)
            x += dt*(v+2*vb+2*vc+vd)/6
            v += dt*(a+2*b+2*c+d)/6
        raise ValueError("No second contact during the supplied interval")


class KickConfig(Config):
    def get_kick_motion_class(self): return KickMotion

    def configure(self):
        super().configure()
        self.register(KickMotion, self.get_kick_motion_class(), singleton=True)
