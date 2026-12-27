"""Independent controls for drum response, actuator work and apparent glide."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import RATE, require


def targets():
    root = Path(__file__).resolve().parents[1]/'fixtures/drives'
    raw = (root/'targets.json').read_bytes()
    audio = (root/'kick.f32').read_bytes()
    require(sha256(raw).hexdigest() ==
            'e3dba06b909d3b9008bf11c8fe25a72225ce7c28795dbd35bed0d15f636e6261'
            and sha256(audio).hexdigest() ==
            '6142fabb6370a6b3cc06f86e6893c328d233e9ca7bb60d12e630825694f0cebb',
            'Changed drum controls')
    table = {k: np.array(v) for k, v in json.loads(raw).items()}
    table['host'] = np.frombuffer(audio, '<f4').astype(float).reshape(3, 2, 2400)
    return table


def pulse(width, triangle):
    result = np.zeros(2400)
    u = (np.arange(width)+.5)/width
    result[:width] = 2*(1-abs(2*u-1))/width if triangle else 1/width
    return result


def timings(data):
    result = []
    for width, pair in zip((24, 72, 48), data, strict=True):
        for signal in pair:
            early = 113+np.argmax(signal[113:263])-np.argmax(signal[:width])
            peaks = np.flatnonzero((signal[480:2280] > signal[479:2279])
                                   & (signal[480:2280] >= signal[481:2281]))
            require(len(peaks) >= 10, 'Missing late peaks')
            result.append((early, RATE/early, RATE/np.diff(peaks).mean()))
    return np.asarray(result)


def decay(speed, offset, count):
    return 20*np.log10(np.linalg.norm(speed[-count:])/np.linalg.norm(speed[offset:offset+count]))
