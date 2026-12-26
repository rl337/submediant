"""Linear open flute with mouth inertance and imposed jet displacement.

The jet law is independent of the passive opening. There is no feedback
from the bore into the prescribed jet motion.
"""
from dataclasses import dataclass
from math import cos, isfinite, sin, tau

import numpy as np
from scipy.optimize import brentq

from .component_model import require
from .wind_acoustics import BoreSolver, Cylinder, JetAperture, WindAcousticsConfig


@dataclass(frozen=True)
class FluteMouth:
    tube: Cylinder
    area_m2: float
    effective_length_m: float

    def __post_init__(self):
        require(isinstance(self.tube, Cylinder) and
                all(isfinite(v) and v > 0 for v in (self.area_m2, self.effective_length_m)),
                'Invalid mouth geometry')


class FluteResponse:
    def __init__(self, bore: BoreSolver):
        self.bore = bore

    def source_flow(self, mouth: FluteMouth, hz: float) -> float:
        """Source flow per unit foot flow for a pressure release at the foot."""
        require(isfinite(hz) and hz > 0, 'Invalid drive')
        air = self.bore.air
        omega = tau*hz
        angle = omega*mouth.tube.length_m/air.speed_m_s
        # Under exp(+iωt), both upstream pressure and mouth load are imaginary.
        pressure = self.bore.characteristic(mouth.tube)*sin(angle)
        load = omega*air.density_kg_m3*mouth.effective_length_m/mouth.area_m2
        return cos(angle) + pressure/load

    def first_mode_hz(self, mouth: FluteMouth) -> float:
        half_wave = self.bore.air.speed_m_s/(2*mouth.tube.length_m)
        return brentq(lambda hz: self.source_flow(mouth, hz), half_wave/2, half_wave)

    def foot_harmonics(self, mouth: FluteMouth, jet: JetAperture, drive_hz: float,
                       displacement: float, samples: int, orders: tuple[int, ...]) -> np.ndarray:
        """Signed cosine amplitudes at the foot per unit jet flow."""
        require(type(samples) is int and samples > 2 and orders and
                all(type(n) is int and 0 < 2*n < samples for n in orders), 'Invalid harmonics')
        values = [jet.transfer(displacement*cos(tau*i/samples)) for i in range(samples)]
        weights = np.fft.rfft(values).real[list(orders)]*2/samples
        balance = np.array([self.source_flow(mouth, n*drive_hz) for n in orders])
        require(np.isfinite(balance).all() and np.all(abs(balance) > 1e-12), 'Unresolved resonance')
        return weights/balance

    def correction_radii(self, tube: Cylinder, hz: np.ndarray, inlet_pa_s_m3: np.ndarray) -> float:
        """Estimate excess path length from a resolved low-frequency reflection slope."""
        require(hz.ndim == 1 and hz.size >= 2 and hz.shape == inlet_pa_s_m3.shape and
                np.isfinite(hz).all() and hz[0] > 0 and np.all(np.diff(hz) > 0) and
                np.isfinite(inlet_pa_s_m3).all(), 'Invalid inlet samples')
        z = inlet_pa_s_m3/self.bore.characteristic(tube)
        require(np.all(abs(z-1) > 1e-12) and np.all(abs(z+1) > 1e-12), 'Missing reflection')
        phase = np.unwrap(np.angle((1-z)/(1+z)))
        k = tau*hz/self.bore.air.speed_m_s
        slope = np.polyfit(k, phase, 1)[0]
        return float((-.5*slope-tube.length_m)/tube.radius_m)


class BoundaryConfig(WindAcousticsConfig):
    def get_flute_response_class(self): return FluteResponse

    def configure(self):
        super().configure()
        self.register(FluteResponse, self.get_flute_response_class(), singleton=True)
