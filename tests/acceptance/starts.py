"""Compare starts with independently rendered voices and pressure travel with theory."""
from hashlib import sha256
import json

import numpy as np

from submediant.brass_attack import BrassMeter, BrassVoices, BoreTransport
from .catalog import ROOT


def targets():
    raw = (ROOT/'tests/fixtures/wind/brass-starts.json').read_bytes()
    if sha256(raw).hexdigest() != 'ec5fa92c58f00e83a55730e3c00340c2fd7ceccefc70d325065218f38dde0327':
        raise ValueError('Brass target revision mismatch')
    return json.loads(raw)


def register_ok(labels):
    wrong = [s in ('octave', 'twelfth') for s in labels[:5]]
    return not any(a and b for a, b in zip(wrong, wrong[1:])) and labels[-5:] == ['intended']*5


OBSERVATIONS = {
    'compare_start': ('onset_error_ms', 'fraction_error', 'aligned', 'register_ok', 'responsive', 'darker'),
    'track_crests': ('cases', 'peak_error', 'ratio_error', 'growing', 'source_misses', 'exit_misses', 'matched_exits'),
}


class StartsActions:
    def __init__(self, meter: BrassMeter, voices: BrassVoices, transport: BoreTransport):
        self.meter, self.voices, self.transport = meter, voices, transport

    def compare_start(self, *, voice: str, level: float):
        row, = [r for r in targets()[voice] if r['level'] == level]
        pitch = 440*2**(-9/12)
        render = {'openhorn': self.voices.lip, 'brazz': self.voices.hybrid}[voice]
        value = row.get('pressure_pa', level)
        signal = render(value, pitch, 48000, 24000)
        reading = self.meter.attack(signal, 48000, pitch, 2000)
        actual, expected = list(reading.registers), row['registers']
        return dict(onset_error_ms=abs(reading.onset_ms-row['onset_ms']),
                    fraction_error=abs(reading.high_fraction-row['high_fraction']),
                    darker=reading.high_fraction < row['high_fraction'],
                    aligned=sum(x == y for x, y in zip(actual[:5], expected[:5])),
                    register_ok=register_ok(actual) and register_ok(expected),
                    responsive=not np.allclose(signal, render(.9*value, pitch, 48000, 24000)))

    def track_crests(self, *, samples: int, hz: float):
        wave = np.sin(2*np.pi*np.arange(samples)/samples)
        grid = targets()['cycles']
        peaks, ratios = [], []
        source_misses = exit_misses = matched_exits = 0
        growing = True
        for pa in sorted({r['pa'] for r in grid}):
            rows = [r for r in grid if r['pa'] == pa]
            bright = wave + rows[-1]['ratio']*np.sin(4*np.pi*np.arange(samples)/samples)
            previous = -1.
            for i, row in enumerate(rows):
                pulse = self.transport.transmit(np.append(pa*wave, 0.), hz*samples, row['x'],
                                                speed_ms=343., density=1.2, beta=1.2)
                peak, ratio = self.meter.cycle(pulse[:-1])
                peaks.append(abs(peak-row['crest']))
                ratios.append(abs(ratio-row['ratio']))
                growing &= ratio > previous
                previous = ratio
                source = self.meter.cycle(pa*bright)[1]
                exit_only = self.meter.cycle(pa*(bright if i == len(rows)-1 else wave))[1]
                if i == len(rows)-1:
                    matched_exits += max(abs(source-ratio), abs(exit_only-ratio)) <= 1e-4
                if 0 < i < len(rows)-1:
                    source_misses += abs(source-row['ratio']) > 1e-4
                    exit_misses += abs(exit_only-row['ratio']) > 1e-4
        return dict(cases=len(ratios), peak_error=max(peaks), ratio_error=max(ratios),
                    growing=growing, source_misses=source_misses, exit_misses=exit_misses,
                    matched_exits=matched_exits)
