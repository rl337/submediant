"""Measure growth before comparing overload and failure clocks."""
from math import log10

import numpy as np


def observe(prefix, frames):
    """Accept only the finite output before a failure, or a complete trace."""
    wave = np.asarray(prefix, float)
    if wave.ndim != 1 or not 1024 <= len(wave) <= frames or not np.isfinite(wave).all():
        raise ValueError('Missing or invalid attack')
    start, end = (np.linalg.norm(wave[i:i+256])/16 for i in (0, 768))
    if not 0 < start < np.inf or not 0 < end < np.inf:
        raise ValueError('Unresolved attack')
    crossings = np.flatnonzero(abs(wave) > 1)
    return (20*(log10(end)-log10(start)), int(crossings[0]) if crossings.size else frames,
            len(wave))
