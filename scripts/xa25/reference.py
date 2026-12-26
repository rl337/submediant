"""Freeze numerical controls from the two local Pajupilli processes."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np


root = Path(sys.argv[1])
raw = (root/'observations.json').read_bytes()
assert raw == (root/'repeat.json').read_bytes()
rows = json.loads(raw)
assert len(rows) == 80
phase = np.arange(288)*2*np.pi*1310/48000
basis = np.column_stack((np.cos(phase), np.sin(phase)))


def measure(signal):
    def pair(section):
        return np.linalg.lstsq(basis[section], signal[section], rcond=None)[0]
    first, last = [np.linalg.norm(pair(s)) for s in (slice(144), slice(144, 288))]
    return [*pair(slice(None)), np.sqrt(np.mean(signal**2)), last/first if first > 1e-12 else None]


def windows(signal):
    parts = signal.reshape(6, 48)
    return np.column_stack((parts@basis[:48], np.sum(parts**2, axis=1))).tolist()


controls = []
for i, key in enumerate(product((0, 100), (17, 29), (8, 18, 32, 46, 60))):
    cases = {}
    for row, mode in zip(rows[4*i:4*i+4], ('intact','silence','open','off'), strict=True):
        assert (row['aim'], row['seed'], row['ramp']) == key and row['condition'] == mode
        jet, pressure, uncut, old, new, load = (np.asarray(row[k], float)
            for k in ('jet','pressure','uncut','old','new','load'))
        assert all(a.shape == (288,) and np.isfinite(a).all() for a in (jet,pressure,uncut,old,new,load))
        balance = (new-old)/2 + load
        if mode == 'intact':
            drive, original = jet, pressure
        if mode == 'silence':
            assert not np.any([jet, pressure, uncut])
        else:
            assert np.array_equal(jet, drive)
        if mode == 'open':
            assert not pressure.any() and uncut.any()
        else:
            assert np.array_equal(pressure, uncut)
        cases[mode] = dict(balance_error=float(max(abs(balance-pressure))),
                           pressure=windows(pressure), target=measure(balance),
                           upstream_peak=float(max(abs(uncut))),
                           crossings=[row['pressure_onset'],row['output_onset']])
    controls.append(dict(key=key, jet=windows(drive), velocity=measure(drive),
                         feedback_delta=float(max(abs(original-pressure))), cases=cases))
data = dict(source=sha256(raw).hexdigest(), rows=controls)
path = root/'xa25-pajupilli.json'
path.write_text(json.dumps(data, separators=(',',':'), allow_nan=False)+'\n')
print(sha256(path.read_bytes()).hexdigest())
