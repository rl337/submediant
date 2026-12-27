"""Render the frozen CORE14 pairs into an offline ABX test on stdout."""
import base64
from pathlib import Path

import numpy as np

from acceptance.config import new_runner
from acceptance.portenergy import PortenergyActions

observer = next(a for a, _ in new_runner().domains if isinstance(a, PortenergyActions))
pairs = np.array([observer.prepare(f)[0] for f in (2, 4, 8, 16)], dtype='<f4')
assert pairs.shape == (4, 2, 2400)
template = Path(__file__).with_name('abx.html').read_text()
print(template.replace('DATA_HERE', base64.b64encode(pairs.tobytes()).decode()), end='')
