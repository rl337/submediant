"""Run from the build folder after compiling wheel_host.c."""
import json
from hashlib import sha256
from subprocess import run

import numpy as np


def capture(key, position):
    args = ['./host', str(key), '0', str(position)]
    a, b = [run(args, capture_output=True, check=True) for _ in range(2)]
    assert (a.stdout, a.stderr) == (b.stdout, b.stderr)
    signal = np.frombuffer(a.stdout, '<f4')[48000:96000].astype(float)
    terminal, gain = a.stderr.split()
    return [int(terminal), float(gain), int(abs(np.fft.rfft(signal)).argmax()),
            float(np.mean(signal**2)**.5), sha256(a.stdout).hexdigest()]


print(json.dumps([capture(k,p) for k in (12,0) for p in (8,5)],indent=2))
