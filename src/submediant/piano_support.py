"""Constrained board mobility and control-stop observations in SI units."""
from dataclasses import dataclass
from math import cos, isfinite, pi, sin

import numpy as np
from pyiv import Config

from .component_model import require
from .luthier_bridge import MechanicalSystem


@dataclass(frozen=True)
class ShearLayer:
    height_m: float
    density_kg_m3: float
    along_pa: float
    across_pa: float
    angle_rad: float

    def __post_init__(self):
        require(isfinite(self.angle_rad) and all(isfinite(v) and v > 0 for v in
                (self.height_m, self.density_kg_m3, self.along_pa, self.across_pa)),
                'Invalid shear layer')

    def tensor(self):
        c, s = cos(self.angle_rad), sin(self.angle_rad)
        axes = np.array([[c, -s], [s, c]])
        return (axes * [self.along_pa, self.across_pa]) @ axes.T


@dataclass(frozen=True)
class PanelCell:
    rib: ShearLayer | None = None
    bridge: ShearLayer | None = None


@dataclass(frozen=True)
class PanelResponse:
    system: MechanicalSystem
    cell_masses_kg: tuple[float, ...]


class ShearPanel:
    """Normal motion only. Each cell has two P1 triangles and independent layer tags."""
    def assemble(self, board: ShearLayer, cells: tuple[tuple[PanelCell, ...], ...],
                 dx_m: float, dy_m: float, loss_per_s: float) -> PanelResponse:
        require(len(cells) >= 2 and len(cells[0]) >= 2 and
                all(len(row) == len(cells[0]) for row in cells)
                and all(isfinite(x) and x > 0 for x in (dx_m, dy_m))
                and isfinite(loss_per_s) and loss_per_s >= 0, 'Invalid panel grid')
        nx, ny = len(cells[0]), len(cells)
        size = (nx-1)*(ny-1)
        require(size <= 64, 'Too many interior ports')
        mass = np.zeros((size, size))
        stiffness = np.zeros_like(mass)
        totals = []
        area = dx_m*dy_m/2
        nodes = np.full((ny+1, nx+1), -1)
        nodes[1:ny, 1:nx] = np.arange(size).reshape(ny-1, nx-1)
        # Corner order is SW, SE, NW, NE. Gradients are constant on each half.
        lower = np.array([[-1, 1, 0], [0, -1, 1]]) / np.array([[dx_m], [dy_m]])
        upper = np.array([[0, 1, -1], [-1, 0, 1]]) / np.array([[dx_m], [dy_m]])
        for y, row in enumerate(cells):
            for x, cell in enumerate(row):
                layers = [layer for layer in (board, cell.rib, cell.bridge) if layer is not None]
                total = 2*area*sum(layer.height_m*layer.density_kg_m3 for layer in layers)
                totals.append(total)
                tensor = sum(layer.height_m*layer.tensor() for layer in layers)
                corners = nodes[y:y+2, x:x+2].ravel()
                local_mass = total*(1+np.eye(3))/24
                for order, gradient in (([0, 1, 3], lower), ([0, 3, 2], upper)):
                    local_stiffness = area*gradient.T @ tensor @ gradient
                    ids = corners[order]
                    active = ids >= 0
                    target = np.ix_(ids[active], ids[active])
                    source = np.ix_(active, active)
                    mass[target] += local_mass[source]
                    stiffness[target] += local_stiffness[source]
        system = MechanicalSystem(mass, stiffness, mass*loss_per_s, np.eye(size))
        return PanelResponse(system, tuple(totals))


@dataclass(frozen=True)
class StopImpulse:
    time_s: float
    impulse_ns: float

    def __post_init__(self):
        require(isfinite(self.time_s) and self.time_s >= 0 and isfinite(self.impulse_ns),
                'Invalid support impulse')


@dataclass(frozen=True)
class ControlTrace:
    switches_s: tuple[float, ...]
    arrivals: tuple[StopImpulse, ...]


class ControlStops:
    """Follow a piecewise linear control from rest at the upper stop."""
    def trace(self, time_s, travel_m, depth_m: float, mass_kg: float,
              press_fraction: float, return_fraction: float) -> ControlTrace:
        times, positions = np.asarray(time_s, float), np.asarray(travel_m, float)
        require(times.ndim == 1 and times.shape == positions.shape and times.size >= 2
                and np.isfinite([times, positions]).all() and np.all(np.diff(times) > 0)
                and times[0] >= 0 and positions[0] == 0 and np.all(positions >= 0)
                and np.all(positions <= depth_m) and min(mass_kg, depth_m) > 0
                and np.isfinite([mass_kg, depth_m]).all()
                and 0 < return_fraction <= press_fraction < 1, 'Invalid control stroke')
        down = False
        switches, arrivals = [], []
        for start, stop, a, b in zip(times[:-1], times[1:], positions[:-1], positions[1:]):
            speed = (b-a)/(stop-start)
            threshold = depth_m*(return_fraction if down else press_fraction)
            if (down and a >= threshold >= b and speed < 0) or (
                    not down and a <= threshold <= b and speed > 0):
                switches.append(float(start+(threshold-a)/speed))
                down = not down
            if speed and b in (0., depth_m):
                arrivals.append(StopImpulse(float(stop), float(mass_kg*speed)))
        return ControlTrace(tuple(switches), tuple(arrivals))


class HousingRadiation:
    """Baffled small piston, finite ring after a momentum jump at retarded times."""
    def pressure(self, arrivals: tuple[StopImpulse, ...], time_s, *, mode_hz: float,
                 loss_per_s: float, mass_kg: float, area_m2: float, distance_m: float,
                 density_kg_m3: float) -> np.ndarray:
        times = np.asarray(time_s, float)
        require(times.ndim == 1 and np.isfinite(times).all()
                and 0 <= loss_per_s < 2*pi*mode_hz and all(isfinite(x) and x > 0 for x in
                (mode_hz, mass_kg, area_m2, distance_m, density_kg_m3)), 'Invalid housing')
        pole = complex(-loss_per_s, np.sqrt((2*pi*mode_hz)**2-loss_per_s**2))
        acceleration = np.zeros_like(times)
        for arrival in arrivals:
            delay = times-arrival.time_s
            active = delay >= 0
            response = (pole**2*np.exp(pole*delay[active])).imag/pole.imag
            acceleration[active] += arrival.impulse_ns/mass_kg*response
        return density_kg_m3*area_m2*acceleration/(2*pi*distance_m)


class PianoSupportConfig(Config):
    def get_shear_panel_class(self): return ShearPanel
    def get_control_stops_class(self): return ControlStops
    def get_housing_radiation_class(self): return HousingRadiation

    def configure(self):
        super().configure()
        self.register(ShearPanel, self.get_shear_panel_class(), singleton=True)
        self.register(ControlStops, self.get_control_stops_class(), singleton=True)
        self.register(HousingRadiation, self.get_housing_radiation_class(), singleton=True)
