"""Observations of the isolated oboe bell on an identical attack clock."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


def observe(signal):
    blocks = np.reshape(signal, (6, 1024))
    t = np.arange(1024)/48000
    harmonics = 440*2**(-11/12)*np.array([1, 2, 5])
    z = blocks@np.exp(-2j*np.pi*np.outer(t, harmonics))/1024
    return np.column_stack((np.sqrt(np.mean(blocks**2, axis=1)), z.real, z.imag))
