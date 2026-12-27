"""Evaluate usable attack coverage separately from synthetic accuracy."""
from .jetquality import controls
from .jettiming import development
from submediant.jet_quality import Resolution, JetQuality


def pairs():
    for role, x, y, lag, truth in controls((41, 53)):
        yield role, x, y, lag, truth
    for x, y in development():
        yield 'attack', x, y, None, None


def limits():
    return Resolution(.7, 4, .05, 200., .2)
