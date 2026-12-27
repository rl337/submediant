"""Measure growth before comparing overload and failure clocks."""
from hashlib import sha256
import json
from math import log10
from pathlib import Path

import numpy as np

from submediant.flute_loop import ReflectedJet, Reflection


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


def captures():
    raw = (Path(__file__).parents[1]/'fixtures/jetgrowth/growth.json').read_bytes()
    if sha256(raw).hexdigest() != '86a6bc327f3f15f1b78e446ddc188e74bfbb5021a61898cde2dc17bcf02ee722':
        raise ValueError('Changed flute growth reference')
    return json.loads(raw)


OBSERVATIONS = {'jet_growth': ('count', 'db_error', 'crossing_error', 'frame_error',
                               'failures', 'missed_at_half')}


class JetgrowthActions:
    def __init__(self, reflected: ReflectedJet):
        self.reflected = reflected

    def jet_growth(self, gain: float):
        errors, failures, missed = [], 0, 0
        for seed, delay, voice, db, overload, failure in captures():
            if voice != gain:
                continue
            drive = (np.random.RandomState(seed).uniform(size=4410)-.5)*2*.1
            prefix = self.reflected.finite_prefix(Reflection(80, delay, voice), drive)
            growth, crossing, first = observe(prefix, len(drive))
            errors.append((abs(growth-db), abs(crossing-overload), abs(first-failure)))
            failures += first < len(drive)
            if failure < len(drive):
                half = self.reflected.finite_prefix(Reflection(80, delay, .5), drive)
                missed += len(half) == len(drive)
        db_error, crossing_error, frame_error = np.max(errors, axis=0)
        return dict(count=len(errors), db_error=db_error, crossing_error=crossing_error,
                    frame_error=frame_error, failures=failures, missed_at_half=missed)
