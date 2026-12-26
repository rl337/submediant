"""Passive transfer through unilateral contact and coupled modal strain.

Pajupilli and PMS motivated the wire model. See docs/inspiration/luthier2-snare.md
and luthier2-crash.md for assumptions and the NESS probe convention.
"""
from dataclasses import dataclass
from math import isfinite, tau

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class DrumMode:
    mass_kg: float
    hz: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in (self.mass_kg, self.hz)), "Invalid drum mode")


@dataclass(frozen=True)
class WireLink:
    tom: DrumMode
    head: DrumMode
    wire: DrumMode
    loss_per_s: float
    gap_m: float
    contact_n_m: float
    link_n_m: float

    def __post_init__(self):
        require(all(isfinite(x) and x >= 0 for x in (
            self.loss_per_s, self.gap_m, self.contact_n_m, self.link_n_m)), "Invalid wire link")


def _step(rate: int, frames: int) -> float:
    require(type(rate) is int and type(frames) is int and min(rate, frames) > 0, "Invalid clock")
    return 1 / rate


class WireCoupling:
    def solve(self, link: WireLink, tom_m_s: float, head_m_s: float,
              rate: int, frames: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return head and wire positions and centered wire velocity from rest positions."""
        dt = _step(rate, frames)
        require(isfinite(tom_m_s) and isfinite(head_m_s), "Invalid strike velocity")
        modes = (link.tom, link.head, link.wire)
        mt, mh, mw = (dt**2 / mode.mass_kg for mode in modes)
        at, ah, aw = (2 - (tau * dt * mode.hz)**2 for mode in modes)
        loss = dt * link.loss_per_s / 2
        t, h, w = np.zeros((3, frames + 2))
        # A ghost frame makes the centered velocity at release equal the strike.
        t[0], h[0] = -(1 + loss) * dt * tom_m_s, -(1 + loss) * dt * head_m_s
        for i in range(1, frames + 1):
            spring = link.link_n_m * (t[i] - h[i])
            contact = link.contact_n_m * max(0., h[i] - w[i] - link.gap_m)
            t[i+1] = (at*t[i] - (1-loss)*t[i-1] - mt*spring) / (1+loss)
            h[i+1] = (ah*h[i] - (1-loss)*h[i-1] + mh*(spring-contact)) / (1+loss)
            w[i+1] = (aw*w[i] - (1-loss)*w[i-1] + mw*contact) / (1+loss)
        require(np.isfinite([t, h, w]).all(), "Nonfinite wire response")
        return h[1:-1], w[1:-1], (w[2:] - w[:-2]) / (2*dt)


@dataclass(frozen=True)
class ModalPair:
    omega: tuple[float, float]
    damping: tuple[float, float]
    potential: tuple[float, float, float, float, float]

    def __post_init__(self):
        require(len(self.omega) == len(self.damping) == 2 and len(self.potential) == 5
                and all(isfinite(x) for x in (*self.omega, *self.damping, *self.potential))
                and min(self.omega) > 0 and min(self.damping) >= 0, "Invalid modal pair")


class PlateTransfer:
    def fit(self, omega: tuple[float, float], damping: tuple[float, float],
            probes: np.ndarray) -> ModalPair:
        """Recover homogeneous quartic strain from cubic restoring forces at (1, j)."""
        require(probes.shape == (4, 2) and np.isfinite(probes).all(), "Invalid force probes")
        x, y = np.linalg.solve(np.vander(np.arange(4.), increasing=True), probes).T
        require(np.allclose(x[1:] * [1, 2, 3], y[:-1] * [3, 2, 1], rtol=1e-7),
                "Inconsistent mixed derivatives")
        return ModalPair(omega, damping, tuple(map(float, (x[0]/4, y[0], y[1]/2, x[3], y[3]/4))))

    def release(self, pair: ModalPair, speed: float, rate: int, frames: int) -> np.ndarray:
        """Advance positions and velocities by RK4, including the initial state."""
        dt = _step(rate, frames)
        require(isfinite(speed), "Invalid release speed")
        k, l = (w*w for w in pair.omega)
        p, q = pair.damping
        a, b, c, d, e = pair.potential

        def slope(x, y, u, v):
            return (u, v, -p*u-k*x-4*a*x**3-3*b*x*x*y-2*c*x*y*y-d*y**3,
                    -q*v-l*y-b*x**3-2*c*x*x*y-3*d*x*y*y-4*e*y**3)

        def advance(state, change, step):
            return tuple(x + step*dx for x, dx in zip(state, change, strict=True))

        state = (0., 0., speed, 0.)
        motion = np.empty((frames + 1, 4))
        motion[0] = state
        for i in range(1, frames + 1):
            first = slope(*state)
            second = slope(*advance(state, first, dt/2))
            third = slope(*advance(state, second, dt/2))
            fourth = slope(*advance(state, third, dt))
            change = ((j+2*m+2*n+r)/6 for j, m, n, r in
                      zip(first, second, third, fourth, strict=True))
            state = advance(state, change, dt)
            motion[i] = state
        require(np.isfinite(motion).all(), "Nonfinite plate response")
        return motion


class TransferConfig(Config):
    def get_wire_coupling_class(self): return WireCoupling
    def get_plate_transfer_class(self): return PlateTransfer

    def configure(self):
        super().configure()
        self.register(WireCoupling, self.get_wire_coupling_class(), singleton=True)
        self.register(PlateTransfer, self.get_plate_transfer_class(), singleton=True)
