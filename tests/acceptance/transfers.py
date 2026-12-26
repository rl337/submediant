"""Matched contact spectra, force balance and direct plucked-loop observations."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require


def relative(x, y):
    require(np.linalg.norm(y) > 0, 'Silent target')
    return float(np.linalg.norm(x-y)/np.linalg.norm(y))


def loop_errors(candidate, host, offset):
    return relative(candidate, host), relative(candidate[offset:], host[offset:])


def contact_errors(candidate, target, known, recovered):
    return relative(candidate[known], target[known]), relative(candidate[recovered], target[recovered])


def load_errors(rows, reference):
    difference = np.max(abs(np.asarray(rows)-reference), axis=0)
    return float(difference[0]), float(max(difference[1:5])), float(difference[5])
