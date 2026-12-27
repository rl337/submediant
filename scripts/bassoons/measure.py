"""Run from a separate directory containing the local capture binary."""
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np

from acceptance.bassoons import observations

data = {}
for hz in (240, 420, 315):
    args = ['./capture', str(hz)]
    raw = subprocess.check_output(args)
    assert raw == subprocess.check_output(args)
    print(hz, sha256(raw).hexdigest())
    pressure, output = np.frombuffer(raw, dtype='<f4').reshape(4096, 2).T
    if hz == 240:
        control = pressure.tobytes()
    assert control == pressure.tobytes()
    data[hz] = [observations(x.astype(float)).tolist() for x in (pressure, output)]
Path('windows.json').write_text(json.dumps(data, separators=(',', ':'))+'\n')
