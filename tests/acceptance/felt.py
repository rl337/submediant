"""Measurements for attacks, departures and load cycles in SI units."""
from math import pi

import numpy as np

from submediant.component_model import require


def pulse_runs(rate, force, compression):
    """Summarize resolved force runs, excluding the intervening free flight."""
    starts, ends = np.flatnonzero(np.diff(np.r_[False, force > 1e-4, False])).reshape(-1, 2).T
    rows = []
    for start, end in zip(starts, ends):
        impulse = force[start:end].sum()/rate
        if impulse <= 1e-6:
            continue
        x = compression[max(start-1, 0):end+1]
        f = force[max(start-1, 0):end+1]
        area = .5*((f[1:]+f[:-1]) @ np.diff(x))
        rows.append([float(impulse), float(max(f)), float(area)])
    require(len(rows) and ends[-1] < len(force), 'Missing complete contact')
    return rows


def return_pulse(rate, amplitude):
    t = np.arange(round(.009*rate)+1)/rate
    return -amplitude*np.sin(pi*np.clip((t-.003)/.002, 0, 1))**2
