"""Opt-in string excitation, quasi-static bridge loading and moving-delay loops."""
from dataclasses import dataclass
from math import hypot

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class ContactPatch:
    center: float
    width: float

    def weights(self, count: int):
        require(count > 0 and 0 <= self.width/2 <= min(self.center, 1-self.center),
                'Patch must lie on the string')
        n = np.arange(1, count+1)
        return np.sin(np.pi*n*self.center)*np.sinc(n*self.width/2)


class PluckResponse:
    """Estimate signed modal gain from uniform patches. Missing modes stay missing."""
    def recover(self, contacts: list[ContactPatch], spectra, floor: float):
        y = np.asarray(spectra, float)
        require(y.ndim == 2 and len(y) == len(contacts) > 0 and np.isfinite(y).all()
                and 0 < floor <= 1, 'Invalid calibration spectra or confidence threshold')
        weights = np.stack([patch.weights(y.shape[1]) for patch in contacts])
        weights[abs(weights) < floor] = 0
        power = np.sum(weights**2, axis=0)
        return np.divide(np.sum(y*weights, axis=0), power,
                         out=np.full(power.shape, np.nan), where=power > 0)


@dataclass(frozen=True)
class PickLoad:
    force_n: float
    string_m: tuple[float, float]
    support_m: tuple[float, float]


class PickEquilibrium:
    """Small-slope midpoint pull with equal motion at both ends."""
    def solve(self, stroke_m: float, direction: tuple[float, float], stiffness_n_m: float,
              length_m: float, tension_n: float, compliance_m_n: float, along: float) -> PickLoad:
        x, y = direction
        require(np.isfinite([x, y, stroke_m, stiffness_n_m, length_m, tension_n,
                             compliance_m_n, along]).all()
                and abs(hypot(x, y)-1) < 1e-9 and min(stiffness_n_m, length_m, tension_n) > 0
                and min(stroke_m, compliance_m_n) >= 0, 'Invalid stroke or elastic parameters')
        projection = x+along*y
        compliance = length_m/(4*tension_n)
        force = stroke_m/(1/stiffness_n_m+compliance+compliance_m_n*projection**2)
        shift = compliance_m_n*projection*force
        return PickLoad(force, (shift+force*compliance*x, shift*along+force*compliance*y),
                        (shift, shift*along))


class PoleFlux:
    """Normalized cylindrical pole field difference. Positive travel closes the gap."""
    def change(self, radius_m: float, length_m: float, gap_m: float, travel_m: float):
        require(np.isfinite([radius_m, length_m, gap_m, travel_m]).all()
                and min(radius_m, length_m, gap_m, gap_m-travel_m) > 0, 'Invalid pole clearance')

        def axial(z):
            return z/hypot(radius_m, z)

        def field(z):
            return axial(z+length_m)-axial(z)

        return field(gap_m-travel_m)-field(gap_m)


class MovingString:
    """Variable delay with cubic interpolation, two-tap loss and sample-wise slew.

    Delay target in samples. State belongs to a complete render including any
    ringing tail. See Hilowitz's GayageumSynth for the separation of direct
    tuning and moving bridge control (docs/inspiration/luthier2-pluck-transfer.md).
    """
    def render(self, excitation, delay_samples, slew: float, loss_mix: float, loop_gain: float,
               return_gain: float):
        signal, delays = np.asarray(excitation, float), np.asarray(delay_samples, float)
        require(signal.ndim == 1 and signal.size and delays.shape == signal.shape
                and np.isfinite(signal).all() and np.isfinite(delays).all() and min(delays) >= 2
                and 0 < slew <= 1 and 0 <= loss_mix <= 1 and 0 <= loop_gain <= 1
                and 0 <= return_gain <= 1, 'Invalid loop trajectory or filter')
        history = np.zeros(len(signal)+4)
        output = np.empty_like(signal)
        lag, previous = float(delays[0]), 0.
        for i, target in enumerate(delays):
            lag += slew*(target-lag)
            whole = int(lag)
            j = i-whole+2
            if j < 0:
                tap = 0.
            else:
                # Newton forward differences from the newest of four neighbours.
                a, b, c, d = history[j:j+4][::-1]
                u = lag-whole+1
                tap = a+u*(b-a+(u-1)/2*(c-2*b+a+(u-2)/3*(d-3*c+3*b-a)))
            output[i] = loop_gain*((1-loss_mix)*tap+loss_mix*previous)
            history[i+4] = signal[i]+return_gain*output[i]
            previous = tap
        return output


class PluckTransferConfig(Config):
    def get_pluck_response_class(self): return PluckResponse
    def get_pick_equilibrium_class(self): return PickEquilibrium
    def get_pole_flux_class(self): return PoleFlux
    def get_moving_string_class(self): return MovingString

    def configure(self):
        super().configure()
        self.register(PluckResponse, self.get_pluck_response_class(), singleton=True)
        self.register(PickEquilibrium, self.get_pick_equilibrium_class(), singleton=True)
        self.register(PoleFlux, self.get_pole_flux_class(), singleton=True)
        self.register(MovingString, self.get_moving_string_class(), singleton=True)
