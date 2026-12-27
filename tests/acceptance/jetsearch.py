"""Evaluate usable attack coverage separately from synthetic accuracy."""
import json
from pathlib import Path

import numpy as np

from submediant.jet_quality import JetQuality, Resolution
from .jetquality import controls
from .jettiming import development


def pairs():
    for role, x, y, lag, truth in controls((41, 53)):
        yield role, x, y, lag, truth
    for x, y in development():
        yield 'attack', x, y, None, None


def limits():
    return Resolution(.7, 4, .05, 200., .2)



OBSERVATIONS = {'search_coverage': ('changed', 'different', 'clear', 'lag', 'pitch', 'false_accepts',
                                    'missing', 'center_fast', 'center_slow', 'offset_fast', 'offset_slow')}


class JetsearchActions:
    def __init__(self, quality: JetQuality):
        self.quality = quality

    def search_coverage(self, width: int, emphasis: float, lower: int, upper: int):
        rows = json.loads((Path(__file__).parents[1]/'fixtures/jetsearch/baseline.json').read_text())
        different = changed = clear = false_accepts = lag_error = pitch_error = missing = 0
        coverage = [0]*4
        for i, (row, (role, x, y, lag, truth)) in enumerate(zip(rows, pairs(), strict=True)):
            old = self.quality.assess(x, y, 48000, 1310., np.arange(910, 1711, 10), 32, limits())
            changed += int(row != [role, old.reading.frames, *old.reading.carrier_hz, old.accepted])
            new = self.quality.assess(x, y, 48000, 1310., np.arange(lower, upper+1, 10), 32,
                                      limits(), width=width, emphasis=emphasis)
            read = new.reading
            different += int(read != old.reading)
            outside = any(not 910 < h < 1710 for h in read.carrier_hz)
            accepted = new.accepted and not outside
            if role == 'clear':
                clear += int(accepted)
                lag_error = max(lag_error, abs(read.frames-lag))
                target = 1310+(np.asarray(truth)-1310)*(256-width)/128
                pitch_error = max(pitch_error, max(abs(read.carrier_hz-target)))
            elif role == 'attack':
                aim, index = divmod(i-72, 4)
                coverage[2*aim+index%2] += int(accepted)
            else:
                false_accepts += int(accepted)
                missing += int(not {'weak': new.weak, 'periodic': new.repeated, 'double': new.mixed,
                                    'edge': new.lag_edge, 'outside': outside}[role])
        return dict(different=different, changed=changed, clear=clear, lag=lag_error, pitch=pitch_error,
                    false_accepts=false_accepts, missing=missing, center_fast=coverage[0],
                    center_slow=coverage[1], offset_fast=coverage[2], offset_slow=coverage[3])
