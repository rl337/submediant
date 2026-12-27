"""Discrimination of lag and carrier peaks in short paired observations."""
from dataclasses import dataclass
from math import isfinite

import numpy as np

from .component_model import require
from .jet_timing import JetTiming, JetTimingConfig, TravelReading


@dataclass(frozen=True)
class Resolution:
    minimum_correlation: float
    separation_frames: int
    minimum_lag_margin: float
    separation_hz: float
    minimum_energy_margin: float

    def __post_init__(self):
        require(0 <= self.minimum_correlation <= 1
                and type(self.separation_frames) is int and self.separation_frames > 0
                and 0 <= self.minimum_lag_margin <= 2
                and isfinite(self.separation_hz) and self.separation_hz > 0
                and 0 <= self.minimum_energy_margin <= 1, 'Invalid peak resolution')


@dataclass(frozen=True)
class TimingQuality:
    reading: TravelReading
    lag_margin: float
    energy_margins: tuple[float, float]
    weak: bool
    repeated: bool
    mixed: bool
    lag_edge: bool
    pitch_edge: bool

    @property
    def accepted(self):
        return not (self.weak or self.repeated or self.mixed or self.lag_edge or self.pitch_edge)


class JetQuality:
    """Compare each selected peak to the strongest sufficiently distant alternative."""
    def __init__(self, timing: JetTiming):
        self.timing = timing

    def assess(self, jet, pressure, rate, fixed_hz, grid_hz, max_lag, limits: Resolution,
               *, width=None, emphasis=0.):
        reading = self.timing.observe(jet, pressure, rate, fixed_hz, grid_hz, max_lag,
                                      width=width, emphasis=emphasis)
        grid = np.asarray(grid_hz, float)
        n = len(jet)-max_lag
        segments = np.lib.stride_tricks.sliding_window_view(np.asarray(pressure, float), n)
        rival = np.abs(np.arange(max_lag+1)-reading.frames) >= limits.separation_frames
        require(rival.any(), 'No competing lag in search')
        correlations = self.timing.delay_scores(jet, pressure, n, emphasis)[rival]
        gap = reading.correlation-float(correlations.max())

        def margin(section, selected):
            alternative = np.abs(grid-selected) >= limits.separation_hz
            require(alternative.any(), 'No competing frequency in search')
            energy = self.timing.fitted_energy(section, rate, grid)
            peak = energy[grid == selected].item()
            require(peak > 0, 'No carrier energy')
            return 1-float(energy[alternative].max())/peak

        windows = self.timing.ends(segments[reading.frames], width)
        margins = tuple(margin(s, h) for s, h in zip(windows, reading.carrier_hz, strict=True))
        return TimingQuality(reading, gap, margins,
                             weak=reading.correlation < limits.minimum_correlation,
                             repeated=gap < limits.minimum_lag_margin,
                             mixed=min(margins) < limits.minimum_energy_margin,
                             lag_edge=reading.frames in (0, max_lag),
                             pitch_edge=any(h in (grid[0], grid[-1]) for h in reading.carrier_hz))


class JetQualityConfig(JetTimingConfig):
    def get_jet_quality_class(self): return JetQuality

    def configure(self):
        super().configure()
        self.register(JetQuality, self.get_jet_quality_class(), singleton=True)
