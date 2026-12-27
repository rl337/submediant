"""Lossless exponential bores and measured modal loads, using exp(+iωt)."""
from dataclasses import dataclass
from math import cos, expm1, hypot, isfinite, pi, sin, sqrt

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import require
from .wind_acoustics import BoreSolver, Cylinder, ImpedanceReader


class ExponentialBore:
    """The cylinder specifies length and inlet radius. Outlet pressure is zero."""

    def __init__(self, bore: BoreSolver):
        self.bore = bore

    def impedance(self, tube: Cylinder, log_area_slope_m_inv: float, k_rad_m: float) -> complex:
        """Inlet pressure per volume flow in Pa s/m³, including the cutoff limit."""
        a = log_area_slope_m_inv/2
        k = k_rad_m
        require(isfinite(a) and a >= 0 and isfinite(k) and k > 0, 'Invalid flare or wavenumber')
        q = sqrt(abs(k-a))*sqrt(k+a)
        x = q*tube.length_m
        require(isfinite(x), 'Unresolved flare')
        if x == 0:
            v, u = tube.length_m, 1.
        elif k > a:
            v, u = sin(x)/q, cos(x)
        else:
            # Common exp(-qx) factor avoids overflow below cutoff.
            v = -expm1(-2*x)/(2*q)
            u = 1-q*v
        return 1j*self.bore.characteristic(tube)*k*v/(u+a*v)

    def resonance(self, tube: Cylinder, log_area_slope_m_inv: float, index: int) -> float:
        """Zero-based closed-open mode in rad/m. Solve in phase above cutoff."""
        a = log_area_slope_m_inv/2
        require(isfinite(a) and a >= 0 and type(index) is int and index >= 0, 'Invalid flare or mode')
        phase = (index+.5)*pi
        if a:
            phase = brentq(lambda x: cos(x)+a*tube.length_m*sin(x)/x,
                           (index+.25)*pi, (index+1)*pi)
        return hypot(phase/tube.length_m, a)


@dataclass(frozen=True)
class ModalPressure:
    pressure_pa: np.ndarray
    power_w: float


class ApertureLoad:
    """Specific impedance in Pa s/m on area-orthonormal modes with outward velocity."""

    def apply(self, impedance: np.ndarray, velocity_m_s: np.ndarray, area_m2: float,
              reciprocity_limit: float) -> ModalPressure:
        z = np.asarray(impedance, dtype=complex)
        v = np.asarray(velocity_m_s, dtype=complex)
        require(isfinite(area_m2) and area_m2 > 0 and isfinite(reciprocity_limit)
                and 0 <= reciprocity_limit < 1 and v.ndim == 1 and v.size
                and z.shape == (v.size, v.size) and np.isfinite(z).all() and np.isfinite(v).all(),
                'Invalid aperture data')
        require(np.linalg.norm(z-z.T) <= reciprocity_limit*np.linalg.norm(z),
                'Nonreciprocal aperture')
        require(np.linalg.eigvalsh((z+z.conj().T)/2)[0] >= 0, 'Active aperture')
        pressure = z@v
        return ModalPressure(pressure, float(area_m2*np.vdot(v, pressure).real/2))


class NormalizedImpedance:
    """Recover SI values at the reference plane of a normalized measurement."""

    def __init__(self, reader: ImpedanceReader):
        self.reader = reader

    def read(self, text: str, columns: str, scale_pa_s_m3: float) -> tuple[tuple[float, complex], ...]:
        require(isfinite(scale_pa_s_m3) and scale_pa_s_m3 > 0, 'Invalid impedance scale')
        rows = tuple((hz, z*scale_pa_s_m3) for hz, z in self.reader.read(text, columns))
        require(all(isfinite(abs(z)) for _, z in rows), 'Invalid scaled impedance')
        return rows


@dataclass(frozen=True)
class ProbePlane:
    """Three standards and pressure ratios at one frequency and reference plane."""
    ratios: tuple[complex, complex, complex]
    loads_pa_s_m3: tuple[complex, complex, complex]

    def impedance(self, ratio: complex) -> complex:
        """Invert the ratio of two linear pressure readings by cross-ratio invariance."""
        x, y, z = self.ratios
        a, b, c = self.loads_pa_s_m3
        # Keep both terms homogeneous so the third standard remains measurable.
        left = (ratio-x)*(y-z)*(b-a)
        right = (ratio-z)*(y-x)*(b-c)
        scale = max(abs(left), abs(right))
        require(isfinite(abs(ratio)) and isfinite(scale) and abs(left-right) > 1e-12*scale,
                'Unresolved impedance pole')
        value = (left*c-right*a)/(left-right)
        require(isfinite(abs(value)), 'Nonfinite impedance')
        return value


class ProbeCalibration:
    """Calibrate a linear probe from three distinct loads in Pa s/m³."""

    def fit(self, ratios, loads_pa_s_m3) -> ProbePlane:
        def standards(values):
            points = tuple(map(complex, values))
            require(len(points) == 3 and all(isfinite(abs(p)) for p in points),
                    'Expected three finite standards')
            limit = 1e-10*max(map(abs, points))
            require(all(abs(p-q) > limit for p, q in zip(points, points[1:]+points[:1])),
                    'Unresolved calibration standards')
            return points

        return ProbePlane(standards(ratios), standards(loads_pa_s_m3))


class BoreGeometryConfig(Config):
    def get_probe_calibration_class(self): return ProbeCalibration
    def get_exponential_bore_class(self): return ExponentialBore
    def get_aperture_load_class(self): return ApertureLoad
    def get_normalized_impedance_class(self): return NormalizedImpedance

    def configure(self):
        super().configure()
        self.register(ProbeCalibration, self.get_probe_calibration_class(), singleton=True)
        self.register(ExponentialBore, self.get_exponential_bore_class(), singleton=True)
        self.register(ApertureLoad, self.get_aperture_load_class(), singleton=True)
        self.register(NormalizedImpedance, self.get_normalized_impedance_class(), singleton=True)
