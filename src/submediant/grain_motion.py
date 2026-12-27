"""Offline timing of individual particle and tool contacts."""
from math import acos, hypot, tau

import numpy as np
from pyiv import Config

from .component_model import require


def gap_statistics(events_s, split_s: float):
    """Return sorted intervals and mean number of impacts per burst."""
    times = np.asarray(events_s, dtype=float)
    require(times.ndim == 1 and len(times) >= 2 and np.isfinite(times).all()
            and times[0] >= 0 and 0 < split_s < np.inf, 'Invalid contact train')
    gaps = np.diff(times)
    require(np.all(gaps >= 0), 'Unordered contacts')
    return np.sort(gaps), len(times)/(1 + np.count_nonzero(gaps > split_s))


def gap_distance(first_s, second_s):
    """Supremum of the empirical gap CDF difference, including ties."""
    points = np.union1d(first_s, second_s)
    def cdf(values):
        return np.searchsorted(values, points, side='right') / len(values)
    return np.max(abs(cdf(first_s) - cdf(second_s)))


def tail_mode_hz(tail, rate: int):
    """Infer the natural frequency of a single freely ringing oscillator."""
    y = np.asarray(tail, dtype=float)
    require(y.ndim == 1 and len(y) >= 4 and np.isfinite(y).all() and rate > 0,
            'Invalid free tail')
    (a, b), _, rank, _ = np.linalg.lstsq(np.column_stack((y[1:-1], y[:-2])), y[2:], rcond=None)
    require(rank == 2 and a*a < -4*b, 'No ringing pair')
    radius = np.sqrt(-b)
    return rate*hypot(acos(a/(2*radius)), np.log(radius))/tau
