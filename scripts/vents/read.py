from pathlib import Path
import hashlib
import json
import numpy as np
from acceptance.vents import moments, track, dominant

folder = Path('build/luthier2/vents')
a,b = [np.load(folder/f'{tag}.npz') for tag in 'ab']
for key in a.files:
    assert np.array_equal(a[key], b[key])
    print(key, hashlib.sha256(a[key].tobytes()).hexdigest())
for key, meter in zip(a.files, (moments, track, dominant)):
    print(key, json.dumps(track(a[key]) if key == 'spectra' else list(map(meter,a[key]))))
