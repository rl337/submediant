"""Generate reference summaries from the Aulos host in this directory."""
from hashlib import sha256
import json
import subprocess
import numpy as np


def capture(gap):
    raw = subprocess.check_output(['./voice', str(gap)])
    assert raw == subprocess.check_output(['./voice', str(gap)])
    samples = np.frombuffer(raw, '<f4').astype(float).reshape(-1, 5)
    phase = np.exp(-2j*np.pi*np.arange(128)*250/48000)
    rows = []
    for frame in samples[-512:].reshape(4, 128, 5):
        row = []
        for trace in (frame[:, 0], frame[:, 4]):
            projection = np.mean(trace*phase)
            row.extend([np.sqrt(np.mean(trace**2)), projection.real, projection.imag])
        rows.append(row)
    return dict(hash=sha256(raw).hexdigest(), windows=rows,
                controls=[*samples[-513, 1:3], samples[-512, 3]])


print(json.dumps({gap: capture(gap) for gap in [48, 379, 400, 367]}, indent=2))
