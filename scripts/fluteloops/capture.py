"""Run from a private directory containing pinned upstream inputs."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import time

import numpy as np


def brochec(delay):
    cells = json.loads(Path("main_valimaki93.ipynb").read_text())["cells"]
    env = {"np":np, "time":time, "print":lambda *args: None}
    np.random.seed(13)
    for i in (1, 2, 3, 4):
        if i == 4:
            env["embochure"] = delay
        if i == 4:
            env["voicedGain"] = .5
        exec("".join(cells[i]["source"]), env)
    return env["output"][:4096]


def waveguide(gain):
    code = Path('flute.cpp').read_text()
    assert code.count('ifeedback2 = 0.4;') == 1
    Path('test.cpp').write_text(code.replace('ifeedback2 = 0.4;', f'ifeedback2 = {gain};'))
    subprocess.run(['g++','-std=c++17','-O2','-ffp-contract=off','-I.','test.cpp','start.cpp','-o','start'], check=True)
    return np.frombuffer(subprocess.check_output(['./start']), '<f8')


def observe(frames):
    rows = frames.reshape(-1, 256)
    spectrum = np.fft.rfft(rows, axis=1)[:, (1, 3, 7)]/256
    return np.column_stack([np.sqrt((rows**2).mean(axis=1)), spectrum.real, spectrum.imag])


records = []
for host, controls in ((brochec, (20, 31)), (waveguide, (.4, .23, .31))):
    for control in controls:
        frames = host(control)
        assert np.isfinite(frames).all()
        np.testing.assert_array_equal(frames, host(control))
        print(host.__name__, control, np.max(abs(frames)), sha256(frames.tobytes()).hexdigest())
        records.append(observe(frames))
    print('contrast', np.linalg.norm(records[-len(controls)]-records[-1])/np.linalg.norm(records[-1]))
Path('windows.json').write_text(json.dumps(np.array(records).tolist(), allow_nan=False)+'\n')
