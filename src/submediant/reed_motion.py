"""Quasi-static inward reed feeding a single dynamic bore resonance.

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


class ReedMotionConfig(Config):
    def get_progressive_lay_class(self): return ProgressiveLay
    def get_reed_resonator_class(self): return ReedResonator
    def get_contact_impulse_class(self): return ContactImpulse

    def configure(self):
        super().configure()
        self.register(ProgressiveLay, self.get_progressive_lay_class(), singleton=True)
        self.register(ReedResonator, self.get_reed_resonator_class(), singleton=True)
        self.register(ContactImpulse, self.get_contact_impulse_class(), singleton=True)
