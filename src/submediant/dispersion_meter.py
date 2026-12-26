"""Impulse phase measurements with gaps for spectral nulls.

Inspired by the frequency-axis comparison in Anders Bargum's diff-apf.
See docs/inspiration/luthier2-dispersion.md for attribution and limitations.
"""
from dataclasses import dataclass

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class DispersionReading:
    magnitude: np.ndarray
    phase_rad: np.ndarray
    delay_s: np.ndarray


class DispersionMeter:
    """Unwrap each resolved band independently. Missing values are NaN."""
    def measure(self, response: np.ndarray, rate_hz: float, bins: int,
                relative_floor: float) -> DispersionReading:
        require(response.ndim == 1 and np.isrealobj(response) and np.isfinite(response).all(),
                'Expected a finite real impulse response')
        require(np.isfinite(rate_hz) and rate_hz > 0 and 0 <= relative_floor < 1,
                'Invalid dispersion settings')
        integer(bins, 1, len(response)//2+1, 'frequency bins')
        require(len(response) > 0, 'Empty response')
        spectrum = np.fft.rfft(response)[:bins]
        magnitude = np.abs(spectrum)
        require(np.isfinite(magnitude).all(), 'Invalid spectrum')
        active = magnitude > relative_floor*magnitude.max()
        phase = np.full(bins, np.nan)
        delay = np.full(bins, np.nan)
        edges = np.flatnonzero(np.diff(active, prepend=False, append=False))
        spacing = 2*np.pi*rate_hz/len(response)
        for start, end in edges.reshape(-1, 2):
            run = np.unwrap(np.angle(spectrum[start:end]))
            phase[start:end] = run
            if len(run) >= 3:
                delay[start+1:end-1] = (run[:-2]-run[2:])/(2*spacing)
        return DispersionReading(magnitude, phase, delay)


class DispersionConfig(Config):
    def get_dispersion_meter_class(self): return DispersionMeter

    def configure(self):
        super().configure()
        self.register(DispersionMeter, self.get_dispersion_meter_class(), singleton=True)
