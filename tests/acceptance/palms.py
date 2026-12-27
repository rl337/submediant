"""Contact, rotating palm, membrane and receiver observations."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures/palms/reference.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            '5e3be53d1834000352d01abacee0b275dc358bf06e0c944e195e1f2d0189c5fd',
            'Changed hand-drum controls')
    with np.load(path) as rows:
        return {name: rows[name].astype(float) for name in rows.files}


def relative(actual, expected):
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


def shares(energy):
    return energy[..., 0]/energy.sum(axis=-1)
