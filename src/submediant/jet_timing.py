"""Short-window travel and dominant-frequency observations for paired signals."""
from dataclasses import dataclass

import numpy as np

from .component_model import require
from .wind_feedback import FeedbackMeter, FeedbackMeterConfig


@dataclass(frozen=True)
class TravelReading:
    frames: int
    correlation: float
    simultaneous_rad: float
    aligned_rad: float
    carrier_hz: tuple[float, float]
    tracked_rad: tuple[float, float]
    fixed_rad: tuple[float, float]


class JetTiming:
    """Estimate signed similarity, without assigning causality to the maximizing lag."""
    def __init__(self, meter: FeedbackMeter):
        self.meter = meter

    def lead(self, jet, pressure, rate, hz, *, bins=2):
        require(type(bins) is int and bins > 0 and bins % 2 == 0
                and len(jet) == len(pressure) and len(jet) % bins == 0
                and len(jet) >= 2*bins, 'Invalid phase windows')
        width = len(jet)//bins

        def windows(samples):
            return [self.meter.project(samples[start:start+width], start, rate, hz)
                    for start in range(0, len(jet), width)]

        reading = self.meter.compare(windows(pressure), windows(jet), rate, hz,
                                     floor_pa=1e-12, floor_m_s=1e-12)
        require(reading.pressure_lead_rad is not None, 'Missing relative phase')
        return reading.pressure_lead_rad

    @staticmethod
    def fitted_energy(section, rate, grid):
        angles = (2*np.pi/rate)*np.outer(grid, np.arange(len(section)))
        c, s = np.cos(angles), np.sin(angles)
        cc, ss, cs = (c*c).sum(axis=1), (s*s).sum(axis=1), (c*s).sum(axis=1)
        det = cc*ss-cs*cs
        require((det > 1e-12*len(section)**2).all(), 'Unresolved fit')
        u, v = c@section, s@section
        return (ss*u*u-2*cs*u*v+cc*v*v)/det

    def dominant(self, section, rate, grid):
        energy = self.fitted_energy(section, rate, grid)
        return float(grid[np.argmax(energy)])

    @staticmethod
    def similarities(x, segments):
        scale = np.linalg.norm(x)*np.linalg.norm(segments, axis=1)
        require((scale > 0).all() and np.isfinite(scale).all(), 'Silent or invalid trace')
        return (segments@x)/scale

    def delay_scores(self, jet, pressure, n, emphasis):
        """Normalize after optional causal pre-emphasis with zero initial history."""
        require(0 <= emphasis < 1, 'Invalid delay emphasis')
        x, y = np.asarray(jet, float)[:n], np.asarray(pressure, float)
        if emphasis:
            x = x-emphasis*np.r_[0., x[:-1]]
            y = y-emphasis*np.r_[0., y[:-1]]
        return self.similarities(x, np.lib.stride_tricks.sliding_window_view(y, n))

    @staticmethod
    def ends(trace, width):
        width = len(trace)//2 if width is None else width
        require(type(width) is int and 4 <= width <= len(trace) and width % 2 == 0,
                'Invalid carrier support')
        return trace[:width], trace[-width:]

    def observe(self, jet, pressure, rate: int, fixed_hz: float, grid_hz, max_lag: int,
                *, width=None, emphasis=0.):
        x, y, grid = (np.asarray(a, float) for a in (jet, pressure, grid_hz))
        require(x.ndim == 1 and x.shape == y.shape and np.isfinite([x, y]).all()
                and type(rate) is int and 0 < fixed_hz < rate/2
                and grid.ndim == 1 and grid.size and np.all(np.diff(grid) > 0)
                and grid[0] > 0 and grid[-1] < rate/2
                and type(max_lag) is int and 0 <= max_lag <= len(x)-16
                and (len(x)-max_lag) % 4 == 0, 'Invalid travel grid')
        n = len(x)-max_lag
        x = x[:n]
        segments = np.lib.stride_tricks.sliding_window_view(y, n)
        similarity = self.delay_scores(x, y, n, emphasis)
        lag = int(np.argmax(similarity))
        aligned = segments[lag]
        windows = tuple(zip(self.ends(x, width), self.ends(aligned, width)))
        hz = tuple(self.dominant(p, rate, grid) for _, p in windows)
        return TravelReading(lag, float(similarity[lag]), self.lead(x, y[:n], rate, fixed_hz),
                             self.lead(x, aligned, rate, fixed_hz), hz,
                             tuple(self.lead(j, p, rate, f) for (j, p), f in zip(windows, hz)),
                             tuple(self.lead(j, p, rate, fixed_hz) for j, p in windows))


class JetTimingConfig(FeedbackMeterConfig):
    def get_jet_timing_class(self): return JetTiming

    def configure(self):
        super().configure()
        self.register(JetTiming, self.get_jet_timing_class(), singleton=True)
