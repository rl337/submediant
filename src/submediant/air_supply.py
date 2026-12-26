"""Regulated wind circuits and small-signal modes of through-plate reeds."""
from dataclasses import dataclass
from math import hypot, isfinite, sqrt, tau
from typing import Sequence

import numpy as np

from .component_model import require
from .wind_acoustics import ReedSolver, WindAcousticsConfig


@dataclass(frozen=True)
class WindChest:
    nominal_pa: float
    reservoir_m3_pa: float
    chest_m3_pa: float
    regulator_m3_s_pa: float
    feed_m3_s_pa: float
    sustained_m3_s: float

    def __post_init__(self):
        require(all(isfinite(v) and v > 0 for v in (
            self.nominal_pa, self.reservoir_m3_pa, self.chest_m3_pa,
            self.regulator_m3_s_pa, self.feed_m3_s_pa)), "Invalid wind circuit")
        require(isfinite(self.sustained_m3_s) and self.sustained_m3_s >= 0, "Invalid steady flow")


class WindSupply:
    def trace(self, chest: WindChest, demand_m3_s: Sequence[float], interval_s: float,
              substeps: int, *, shared: bool) -> tuple[np.ndarray, np.ndarray]:
        """Local pressure deviations (Pa) at sustained and switched outlets, including t=0.

        Demand is piecewise constant at nominal pressure. Separate circuits each
        start from the same steady load and have their own regulator.
        """
        require(isfinite(interval_s) and interval_s > 0 and type(substeps) is int
                and substeps > 0 and type(shared) is bool, "Invalid supply sampling")
        dt = interval_s/substeps

        def rates(r, p, extra):
            feed = chest.feed_m3_s_pa*(r-p)
            require(isfinite(r) and isfinite(p) and p > -chest.nominal_pa, "Unstable supply step")
            out = (chest.sustained_m3_s+extra)*sqrt(1+p/chest.nominal_pa)
            return ((-chest.regulator_m3_s_pa*r-feed)/chest.reservoir_m3_pa,
                    (feed+chest.sustained_m3_s-out)/chest.chest_m3_pa)

        def circuit(demand):
            r = p = 0.
            pressure = [p]
            for extra in demand:
                require(isfinite(extra) and extra >= 0, "Invalid outlet demand")
                for _ in range(substeps):
                    a, b = rates(r, p, extra)
                    c, d = rates(r+dt*a/2, p+dt*b/2, extra)
                    e, f = rates(r+dt*c/2, p+dt*d/2, extra)
                    g, h = rates(r+dt*e, p+dt*f, extra)
                    r += dt*(a+2*c+2*e+g)/6
                    p += dt*(b+2*d+2*f+h)/6
                    require(isfinite(r) and isfinite(p) and p > -chest.nominal_pa, "Unstable supply step")
                pressure.append(p)
            return np.asarray(pressure)

        switched = circuit(demand_m3_s)
        steady = switched.copy() if shared else circuit([0.]*len(demand_m3_s))
        return steady, switched


@dataclass(frozen=True)
class TonguePair:
    gap_m: float
    length_m: float
    width_m: float
    offset_m: float
    blow_hz: float
    draw_hz: float
    effective_m2: float
    stiffness_n_m: float
    quality: float
    inertance_kg_m4: float

    def __post_init__(self):
        require(isfinite(self.offset_m) and all(isfinite(v) and v > 0 for v in (
            self.gap_m, self.length_m, self.width_m, self.blow_hz, self.draw_hz,
            self.effective_m2, self.stiffness_n_m, self.quality, self.inertance_kg_m4)),
            "Invalid tongue pair")


class FreeReed:
    def __init__(self, reed: ReedSolver):
        self.reed = reed
        nodes, self.weights = np.polynomial.legendre.leggauss(32)
        self.positions = (nodes+1)/2

    def opening(self, pair: TonguePair, offset_m: float) -> tuple[float, float]:
        """Slot area and its derivative with respect to tip displacement."""
        require(isfinite(offset_m), "Invalid tip displacement")
        tip = hypot(pair.gap_m, offset_m)
        side = np.hypot(pair.gap_m, self.positions*offset_m)
        # The two sides cancel the half-width of the transformed integration interval.
        area = pair.width_m*tip + pair.length_m*(self.weights @ side)
        slope = pair.width_m*offset_m/tip + pair.length_m*(
            self.weights @ (self.positions**2*offset_m/side))
        return float(area), float(slope)

    def flow(self, pair: TonguePair, offset_m: float, pressure_pa: float) -> float:
        return self.reed.flow(self.opening(pair, offset_m)[0], pressure_pa)

    def mode(self, pair: TonguePair, pressure_pa: float,
             participation: float | None = None) -> tuple[float, float]:
        """Growth per second and Hz nearest the driven tongue. None removes its partner."""
        require(isfinite(pressure_pa) and pressure_pa != 0, "Mode needs nonzero pressure")
        require(participation is None or 0 <= participation <= 1, "Invalid passive participation")
        active, passive = pair.blow_hz, pair.draw_hz
        if pressure_pa < 0:
            active, passive = passive, active
        force = pair.effective_m2
        load = 0. if participation is None else participation
        density = self.reed.air.density_kg_m3
        speed = sqrt(2*abs(pressure_pa)/density)
        offset = pair.offset_m + abs(pressure_pa)*force/pair.stiffness_n_m
        area, slope = self.opening(pair, offset)
        # State is displacement and velocity for each tongue, then duct flow.
        pressure = density*speed/area*np.array([-slope*speed, -force, 0., -load*force, 1.])
        matrix = np.zeros((5, 5))
        for i, hz, scale in ((0, active, 1.), (2, passive, load)):
            omega = tau*hz
            matrix[i, i+1] = 1
            matrix[i+1, i:i+2] = -omega**2, -omega/pair.quality
            matrix[i+1] += pressure*(scale*force*omega**2/pair.stiffness_n_m)
        matrix[4] = -pressure/pair.inertance_kg_m4
        if participation is None:
            matrix = matrix[np.ix_([0, 1, 4], [0, 1, 4])]
        poles = np.linalg.eigvals(matrix)
        modes = poles[poles.imag > 0]
        require(len(modes) > 0, "No oscillatory reed mode")
        pole = min(modes, key=lambda p: abs(p.imag/tau-active))
        return float(pole.real), float(pole.imag/tau)


class SupplyConfig(WindAcousticsConfig):
    def get_wind_supply_class(self): return WindSupply
    def get_free_reed_class(self): return FreeReed

    def configure(self):
        super().configure()
        self.register(WindSupply, self.get_wind_supply_class(), singleton=True)
        self.register(FreeReed, self.get_free_reed_class(), singleton=True)
