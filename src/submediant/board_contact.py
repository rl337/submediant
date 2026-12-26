"""A single freely ringing partial striking a moving unilateral stop."""
from dataclasses import dataclass
from math import isfinite, tau

from .component_model import require


@dataclass(frozen=True)
class Fingerboard:
    clearance_m: float
    retreat_m_s: float
    stiffness: float
    approach_s_m: float

    def __post_init__(self):
        require(all(isfinite(v) and v >= 0 for v in (self.clearance_m, self.retreat_m_s,
                                                       self.stiffness, self.approach_s_m)),
                "Invalid fingerboard")

    def force(self, t, x, v):
        compression = max(0., x-self.clearance_m-self.retreat_m_s*t)
        approach = max(0., v-self.retreat_m_s)
        return self.stiffness*compression**1.5*(1+self.approach_s_m*approach)


class BoardContact:
    def motion(self, board: Fingerboard, mass_kg: float, damped_hz: float, loss_per_s: float,
               initial_m: float, rate: int, frames: int):
        """Yield position, velocity and repulsive force at each boundary, including launch."""
        require(type(rate) is int and type(frames) is int and frames > 0 and 0 < damped_hz < rate/2
                and mass_kg > 0 and loss_per_s >= 0 and
                all(map(isfinite, (mass_kg, loss_per_s, initial_m))), "Invalid ringing mode")
        dt = 1/rate
        omega2 = (tau*damped_hz)**2+loss_per_s**2

        def acceleration(t, x, v):
            return -omega2*x-2*loss_per_s*v-board.force(t, x, v)/mass_kg

        x, v = initial_m, 0.
        for index in range(frames):
            t = index*dt
            yield x, v, board.force(t, x, v)
            # Classical fourth-order Runge–Kutta with a moving stop at each substep.
            a = acceleration(t, x, v)
            u = v+dt*a/2
            b = acceleration(t+dt/2, x+dt*v/2, u)
            w = v+dt*b/2
            c = acceleration(t+dt/2, x+dt*u/2, w)
            z = v+dt*c
            d = acceleration(t+dt, x+dt*w, z)
            x += dt*(v+2*u+2*w+z)/6
            v += dt*(a+2*b+2*c+d)/6
        yield x, v, board.force(frames*dt, x, v)
