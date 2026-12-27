"""Steady supplies from rest, without attacks selected by peak amplitude."""
from itertools import product

import numpy as np

from submediant.reed_motion import ReedDrive, ReedInlet, TonguedReed
from submediant.register_tracks import GuideBreath, RegisterMeter, VentGuide
from .vents import cylinder


def runs(voice: GuideBreath, reed: TonguedReed):
    for lip, vent, pressure in product((50, 95, 145), (0., .5), (2400, 4600, 7800)):
        guide = VentGuide(cylinder(), 48000, vent, .9997247107409202, .37)
        yield (lip, vent, pressure), voice.blow(guide, pressure, lip, 48000), 48000, (20., 450.)
    for tune, hz, level in product((600, 1000, 1400), (125, 187.5), (.38, .60, .86)):
        inlet = ReedInlet(ReedDrive(22., .4, .01, 0.), tune/hz, .2, 0., .08)
        wave = reed.respond(inlet, np.full(12000, level), int(12000/hz), 0)
        yield (tune, hz, level), wave.pressure, 12000, (.6*hz, 3.5*hz)
