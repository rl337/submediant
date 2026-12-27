"""Pinned plate hosts and independent reference bars for numerical comparisons."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from submediant.component_model import require

DIGESTS = {
    'bar.json': 'a7d39d3a7d240d47d27db4051666b362422cef6d219b5cee2a700f6d034ed710',
    'grid.txt': '3d2bb3204a245f869c331fbbe4e05690aac5997f1a6fbe185b81af4a1be8ba41',
    'mag.json': 'da2e330465c8edb266c150f53b893aa814b548d7eb26a250921031a2ac3e5e1d',
}


def reference(name):
    path = Path(__file__).resolve().parents[1]/'fixtures/bending'/name
    data = path.read_bytes()
    require(sha256(data).hexdigest() == DIGESTS[name], 'Changed plate or bar evidence')
    return np.loadtxt(path, delimiter=',') if name == 'grid.txt' else json.loads(data)


def upper_rms(hz, target):
    return np.sqrt(np.mean((hz[1:]/target[1:]-1)**2))


def modes(nx, ny):
    x, y = np.meshgrid(np.linspace(0, np.pi, nx+1), np.linspace(0, np.pi, ny+1))
    return np.stack([np.sin(i*x)*np.sin(j*y) for i, j in ((1, 1), (2, 1), (1, 2))], axis=-1)
