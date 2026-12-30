"""Steady supplies from rest, without attacks selected by peak amplitude."""
from pathlib import Path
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


OBSERVATIONS = {'approach_note': ('prefix_error', 'memory', 'history', 'repeat_error'),
                'map_branches': ('changed', 'lip', 'reed', 'lip_pairs', 'reed_pairs', 'controls')}


class BranchesActions:
    def __init__(self, voice: GuideBreath, reed: TonguedReed, meter: RegisterMeter):
        self.voice, self.reed, self.meter = voice, reed, meter

    def map_branches(self):
        rows = (Path(__file__).parents[1]/'fixtures/branches/baseline.txt').read_text().splitlines()
        changed = 0
        retained, pairs = [0, 0], [0, 0]
        groups = {}
        for row, (key, wave, rate, band) in zip(rows, runs(self.voice, self.reed), strict=True):
            result = self.meter.read(wave, rate, rate//4, band=band)
            changed += int(row.split() != list(map(str, (*key, result.state, result.last_hz))))
            family = int(rate == 12000)
            if self.meter.periodic(wave, rate, rate//4, band=band):
                retained[family] += 1
                groups.setdefault((family, *key[:2]), []).append(result.last_hz)
        for (family, *_), hz in groups.items():
            pairs[family] += int(1200*np.log2(max(hz)/min(hz)) >= 700)
        t = np.arange(12000)/12000
        a, b = (np.sin(t*2*np.pi*f) for f in (120, 360))
        checks = [self.meter.periodic(w, 12000, 3000, band=(70., 450.))
                  for w in (a, b, a+2*b, a*np.exp(-10*t))]
        return dict(changed=changed, lip=retained[0], reed=retained[1],
                    lip_pairs=pairs[0], reed_pairs=pairs[1], controls=checks == [True, True, False, False])

    def approach_note(self, *, pressure_pa: float):
        guide = VentGuide(cylinder(), 48000, .5, .9997247107409202, .37)
        # Preserve the original attack, sweep for 25 ms, then hold for 50 ms.
        paths, errors = [], []
        for start in (50., 145.):
            tuning = np.r_[np.full(2400, start), np.linspace(start, 95., 1200, endpoint=False),
                           np.full(2400, 95.)]
            full = self.voice.follow(guide, pressure_pa, tuning)
            held = self.voice.blow(guide, pressure_pa, start, 2400)
            errors.append(np.max(abs(held-full[:2400])))
            paths.append(full[-2400:])
        fresh = self.voice.blow(guide, pressure_pa, 95., 2400)
        repeat = self.voice.follow(guide, pressure_pa, tuning)
        return dict(prefix_error=max(errors), memory=min(np.linalg.norm(y-fresh) for y in paths),
                    history=np.linalg.norm(paths[1]-paths[0]),
                    repeat_error=np.max(abs(repeat-full)))
