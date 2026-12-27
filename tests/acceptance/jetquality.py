"""Calibration and reserved pairs with independent timing and pitch truth."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from submediant.jet_quality import JetQuality, Resolution
from .jettiming import development


def controls(seeds):
    t = np.arange(288)
    for seed, slope, delay in product(seeds, (-1.5, 1.5), (4, 13, 26)):
        rng = np.random.default_rng([seed, int(slope > 0), delay])
        phase = rng.uniform(0., 2*np.pi)
        for role in ('clear', 'weak', 'periodic', 'double', 'edge', 'outside'):
            lag = {'periodic': 1, 'edge': 32 if slope > 0 else 0}.get(role, delay)
            center = 1850 if role == 'outside' else 1310

            def signal(n):
                a = 2*np.pi*n/48000
                if role == 'periodic':
                    return np.cos(phase+1600*a)
                if role == 'double':
                    return np.cos(phase+1125*a)+np.cos(phase+1500*a)
                return np.cos(phase+center*a+np.pi*slope*(n-127.5)**2/48000)

            x = signal(t)+rng.normal(0., .04, len(t))
            noise = 2. if role == 'weak' else .04
            y = .3*(signal(t-lag)+rng.normal(0., noise, len(t)))
            truth = None if role in ('periodic', 'double') else (center-64*slope, center+64*slope)
            yield role, x, y, lag, truth


def reserved():
    return controls((7, 13, 19))


def snapshot(reading):
    return [reading.frames, round(reading.correlation, 9), *reading.carrier_hz]


OBSERVATIONS = {
    'jet_selection': ('clear', 'adverse', 'retained', 'false_accepts', 'missing_warnings',
                      'lag_error', 'pitch_error', 'changed'),
    'jet_coverage': ('center_fast', 'center_slow', 'offset_fast', 'offset_slow',
                     'count', 'weak', 'changed'),
}


class JetqualityActions:
    def __init__(self, quality: JetQuality):
        self.quality = quality
        path = Path(__file__).parents[1]/'fixtures/jetquality/readings.json'
        self.frozen = json.loads(path.read_text())

    def assess(self, x, y):
        return self.quality.assess(x, y, 48000, 1310., np.arange(910, 1711, 10), 32,
                                   Resolution(.7, 4, .05, 200., .2))

    def jet_selection(self):
        clear = adverse = retained = false_accepts = changed = missing = 0
        lag_error = pitch_error = 0
        for row, (role, x, y, lag, truth) in zip(self.frozen[:-8], reserved(), strict=True):
            result = self.assess(x, y)
            r = result.reading
            changed += int(row != [role, *snapshot(r)])
            if role == 'clear':
                clear += 1
                retained += int(result.accepted)
                lag_error = max(lag_error, abs(r.frames-lag))
                pitch_error = max(pitch_error, *(abs(f-t) for f, t in zip(r.carrier_hz, truth)))
            else:
                adverse += 1
                false_accepts += int(result.accepted)
                missing += int(not {'weak': result.weak, 'periodic': result.repeated,
                                    'double': result.mixed, 'edge': result.lag_edge,
                                    'outside': result.pitch_edge}[role])
        return dict(clear=clear, adverse=adverse, retained=retained, false_accepts=false_accepts,
                    missing_warnings=missing, lag_error=lag_error, pitch_error=pitch_error,
                    changed=changed)

    def jet_coverage(self):
        coverage = dict(center_fast=0, center_slow=0, offset_fast=0, offset_slow=0)
        changed = weak = 0
        attacks = development()
        keys = product(('center', 'offset'), (17, 29), ('fast', 'slow'))
        for (aim, _, ramp), row, (x, y) in zip(keys, self.frozen[-8:], attacks, strict=True):
            result = self.assess(x, y)
            changed += int(row != ['development', *snapshot(result.reading)])
            coverage[f'{aim}_{ramp}'] += int(result.accepted)
            weak += int(result.weak)
        return dict(**coverage, count=len(attacks), weak=weak, changed=changed)
