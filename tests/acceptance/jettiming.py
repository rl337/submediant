"""Analytic chirps and independent direct least squares on development data."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import numpy as np

from submediant.jet_timing import JetTiming


def development():
    raw = (Path(__file__).parents[1]/'fixtures/jettiming/prefixes.json').read_bytes()
    if sha256(raw).hexdigest() != '99461320026561b50b0764686ab84f225733ece0fc2744fd33ad89488aa5b04b':
        raise ValueError('Changed jet timing controls')
    return np.asarray(json.loads(raw)).transpose(0, 2, 1)


def chirps():
    for slope, phase, lag in product((-2., 2.), (.4, 1.2), (3, 9, 15)):
        def wave(t):
            return np.cos(phase+2*np.pi/48000*(1310*t+slope/2*(t-127.5)**2))
        ticks = np.arange(288)
        yield wave(ticks), .3*wave(ticks-lag), lag, slope


def fit(x, hz):
    phase = 2*np.pi*hz*np.arange(len(x))/48000
    basis = np.stack([np.cos(phase), np.sin(phase)], axis=1)
    terms = np.linalg.lstsq(basis, x, rcond=None)[0]
    return np.linalg.norm(x-basis@terms), complex(terms[0], -terms[1])


def lead(x, y, hz=1310):
    return np.angle(fit(y, hz)[1]*fit(x, hz)[1].conjugate())


def reference(x, y):
    def coefficient(offset):
        section = y[offset:offset+256]
        return sum(section*x[:256])/np.sqrt(sum(section**2)*sum(x[:256]**2))

    lag = max(range(33), key=coefficient)
    aligned = y[lag:lag+256]
    halves = []
    for start in (0, 128):
        a, b = x[start:start+128], aligned[start:start+128]
        hz = min(range(910, 1711, 10), key=lambda h: fit(b, h)[0])
        halves.append((hz, lead(a, b, hz), lead(a, b)))
    return lag, coefficient(lag), lead(x, y), lead(x[:256], y[:256]), lead(x[:256], aligned), halves


OBSERVATIONS = {
    'jet_travel': ('delay', 'frequency', 'drift', 'aligned', 'baseline', 'count'),
    'jet_carrier': ('delay', 'frequency', 'phase', 'score', 'negative', 'bounds', 'count'),
}


class JettimingActions:
    def __init__(self, timing: JetTiming):
        self.timing = timing

    def measure(self, x, y):
        return self.timing.observe(x, y, 48000, 1310., np.arange(910, 1711, 10), 32)

    def jet_travel(self):
        offsets, pitch, shifts, lead_errors, baseline = [], [], [], [], []
        for x, y, lag, slope in chirps():
            result = self.measure(x, y)
            early, late = result.carrier_hz
            offsets.append(abs(result.frames-lag))
            pitch.extend((abs(early-(1310-64*slope)), abs(late-(1310+64*slope))))
            shifts.append(abs(late-early-128*slope))
            lead_errors.extend(map(abs, (result.aligned_rad, *result.tracked_rad)))
            baseline.append(abs(self.timing.lead(x, y, 48000, 1310., bins=6)))
        return dict(delay=max(offsets), frequency=max(pitch), drift=max(shifts),
                    aligned=max(lead_errors), baseline=min(baseline), count=len(offsets))

    def jet_carrier(self):
        errors, angles, delays, scores = [], [], [], []
        bounds = negative = 0
        for x, y in development():
            result = self.measure(x, y)
            lag, score, historical, raw, aligned, halves = reference(x, y)
            delays.append(abs(result.frames-lag))
            scores.append(abs(result.correlation-score))
            negative += int(result.correlation < 0)
            angles.extend((self.timing.lead(x, y, 48000, 1310., bins=6)-historical,
                           result.simultaneous_rad-raw, result.aligned_rad-aligned))
            for i, (hz, tracked, fixed) in enumerate(halves):
                errors.append(abs(result.carrier_hz[i]-hz))
                bounds += int(result.carrier_hz[i] in (910., 1710.))
                angles.extend((result.tracked_rad[i]-tracked, result.fixed_rad[i]-fixed))
        return dict(delay=max(delays), frequency=max(errors), phase=max(map(abs, angles)),
                    score=max(scores), negative=negative, bounds=bounds, count=len(delays))
