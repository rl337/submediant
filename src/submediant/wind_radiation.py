"""Compact exterior loads and half-space observations with exp(+iωt)."""
from dataclasses import dataclass
from math import isfinite, tau

import numpy as np

from .component_model import require
from .wind_acoustics import BoreSection, BoreSolver, Cylinder


@dataclass(frozen=True)
class BellField:
    inlet_pa_s_m3: complex
    microphone_pa: complex


class WindRadiation:
    """Single-cylinder response and reciprocal compact aperture coupling."""

    def __init__(self, bore: BoreSolver):
        self.bore = bore

    def observe(self, tube: Cylinder, hz: float, reflection: complex, distance_m: float,
                *, resonance_hz: float | None = None, quality: float = 1.) -> BellField:
        """Use a unit forward pressure at the inlet. Apply coloration downstream."""
        require(isfinite(distance_m) and distance_m > 0 and abs(reflection) <= 1+1e-12
                and reflection != 1, "Invalid listener distance or exit reflection")
        air = self.bore.air
        zc = self.bore.characteristic(tube)
        load = zc*(1+reflection)/(1-reflection)
        inlet = self.bore.impedance([BoreSection(tube)], hz, load)
        k = tau*hz/air.speed_m_s
        flow = np.exp(-1j*k*tube.length_m)*(1-reflection)/zc
        pressure = 1j*air.density_kg_m3*hz*flow*np.exp(-1j*k*distance_m)/distance_m
        if resonance_hz is not None:
            require(isfinite(resonance_hz) and resonance_hz > 0 and isfinite(quality)
                    and quality > 0, "Invalid observation filter")
            ratio = hz/resonance_hz
            pressure /= 1-ratio**2+1j*ratio/quality
        return BellField(inlet, pressure)

    def mutual(self, kd: np.ndarray, order: int) -> np.ndarray:
        """Half-space interaction normalized by self resistance, kd = wavenumber × separation."""
        kd = np.asarray(kd, dtype=float)
        require(kd.ndim == 1 and kd.size and np.isfinite(kd).all() and (kd > 0).all()
                and type(order) is int and order > 0, "Invalid separation or quadrature")
        directions, weights = np.polynomial.legendre.leggauss(order)
        return np.cos(np.outer(kd, directions)) @ weights/2 + 1j*np.cos(kd)/kd

    def reciprocal_passive(self, impedance: np.ndarray, tolerance: float) -> bool:
        """Check reciprocity separately from real power under every joint drive."""
        z = np.asarray(impedance, dtype=complex)
        require(z.ndim == 2 and z.shape[0] == z.shape[1] and z.size and np.isfinite(z).all()
                and isfinite(tolerance) and tolerance >= 0, "Invalid impedance matrix")
        return bool(np.max(abs(z-z.T)) <= tolerance and
                    np.linalg.eigvalsh((z+z.conj().T)/2)[0] >= -tolerance)
