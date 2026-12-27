"""Electrostatic conversion and small-signal pressure and flow in reed instruments."""
from dataclasses import dataclass
from math import isfinite, sqrt, tau

import numpy as np

from .air_supply import FreeReed, SupplyConfig, TonguePair
from .component_model import require
from .wind_acoustics import AirProperties


class CapacitivePickup:
    """Ideal constant-bias parallel plates. Each displacement is in resting gaps."""
    def charge(self, displacement, *, shared: bool) -> np.ndarray:
        x = np.asarray(displacement, dtype=float)
        require(x.ndim == 2 and x.size and np.isfinite(x).all() and type(shared) is bool,
                "Expected finite displacement per reed and sample")
        if shared:
            x = x.sum(axis=0, keepdims=True)
        require(np.all(x < 1.), "Closed pickup gap")
        return (x/(1.-x)).sum(axis=0)


@dataclass(frozen=True)
class AirCell:
    """Shunt compliance (m³/Pa) and series duct inertance (kg/m⁴), resistance (Pa s/m³)."""
    compliance: float
    inertance: float
    resistance: float

    def __post_init__(self):
        require(all(isfinite(x) and x > 0 for x in (self.compliance, self.inertance))
                and isfinite(self.resistance) and self.resistance >= 0, "Invalid air cell")


@dataclass(frozen=True)
class SlotResponse:
    inlet_m3_s: complex
    pipe_pa: complex
    slot_m3_s: complex


@dataclass(frozen=True)
class CellDynamics:
    """State order is tongue displacement, velocity, chamber pressure and duct flow."""
    matrix: np.ndarray
    forcing: np.ndarray

    def response(self, hz: float) -> np.ndarray:
        """Steady particular solution per pascal, positive exponential convention."""
        require(isfinite(hz) and hz > 0, "Invalid forcing frequency")
        return np.linalg.solve(1j*tau*hz*np.eye(4)-self.matrix, self.forcing)

    def growth(self, hz: float) -> float:
        require(isfinite(hz) and hz > 0, "Invalid mode frequency")
        roots = np.linalg.eigvals(self.matrix)
        poles = roots[roots.imag > 0]
        require(len(poles) > 0, "No oscillatory mode")
        return float(min(poles, key=lambda z: abs(z.imag-tau*hz)).real)


class ReedPorts:
    """Positive bias across the isolated blow tongue. Small perturbations in SI units."""
    def __init__(self, reed: FreeReed, air: AirProperties):
        self.air = air
        self.reed = reed

    def _linearize(self, pair: TonguePair, pressure_pa: float):
        require(isfinite(pressure_pa) and pressure_pa > 0, "Need positive tongue bias")
        compliance = pair.effective_m2/pair.stiffness_n_m
        area, slope = self.reed.opening(pair, pair.offset_m + compliance*pressure_pa)
        speed = sqrt(2*pressure_pa/self.air.density_kg_m3)
        omega = tau*pair.blow_hz
        # Tongue acceleration per Pa, linearized aperture flow and pressure conductance.
        return (omega, omega**2*compliance, speed*slope, area*speed/(2*pressure_pa))

    def supply(self, pair: TonguePair, pressure_pa: float, load: AirCell) -> CellDynamics:
        """Duct feeds the chamber upstream of the tongue. Load replaces pair inertance."""
        w, force, slope, conductance = self._linearize(pair, pressure_pa)
        mass = load.inertance
        matrix = np.array([[0., 1., 0., 0.],
                           [-w*w, -w/pair.quality, force, 0.],
                           [-slope, -pair.effective_m2, -conductance, 1.],
                           [0., 0., -1./mass, -load.resistance/mass]])
        matrix[2] /= load.compliance
        return CellDynamics(matrix, np.array([0., 0., 0., 1./mass]))

    def slot(self, pair: TonguePair, pressure_pa: float, load: AirCell, hz: float) -> SlotResponse:
        """Tongue feeds a downstream pipe volume vented through a slot."""
        w, force, slope, conductance = self._linearize(pair, pressure_pa)
        mass = load.inertance
        matrix = np.array([[0., 1., 0., 0.],
                           [-w*w, -w/pair.quality, -force, 0.],
                           [slope, pair.effective_m2, -conductance, -1.],
                           [0., 0., 1./mass, -load.resistance/mass]])
        matrix[2] /= load.compliance
        forcing = np.array([0., force, conductance/load.compliance, 0.])
        x, v, p, u = CellDynamics(matrix, forcing).response(hz)
        return SlotResponse(slope*x + pair.effective_m2*v + conductance*(1-p), p, u)


class ReedPortsConfig(SupplyConfig):
    def get_capacitive_pickup_class(self): return CapacitivePickup
    def get_reed_ports_class(self): return ReedPorts

    def configure(self):
        super().configure()
        self.register(CapacitivePickup, self.get_capacitive_pickup_class(), singleton=True)
        self.register(ReedPorts, self.get_reed_ports_class(), singleton=True)
