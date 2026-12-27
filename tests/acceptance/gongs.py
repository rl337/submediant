"""Observe transfer between transverse modes, strain energy and source work."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures/gongs/state.npy'
    require(sha256(path.read_bytes()).hexdigest() ==
            '040c8c2f64189c052e48bfd6f8b4d6ff5b35f8dc948c23e6d9ae98b2c4792db3',
            'Changed VKGong trace')
    data = np.load(path)
    require(data.shape == (10, 71, 8) and np.isfinite(data).all() and
            (data[:, :, :4] == data[:, :1, :4]).all(), 'Incomplete VKGong capture')
    return {tuple(row[0, :4]): row[:, 4:] for row in data}


def conversion(trace, field):
    x, y, vx, vy = trace.T
    lower = .5*(vx**2+(2*np.pi*100*x)**2)
    upper = .5*(vy**2+(2*np.pi*300*y)**2)
    stress = .25*(field*1e5*(x*x+.7*x*y+.75*y*y))**2
    total = lower + upper + stress
    require(min(total) > 0, 'No launch')
    return total[0], max(upper/total), max(stress/total), max(abs(total/total[0]-1))


def pair_target(amplitude, gain, times, feedback):
    phase = amplitude*gain*times
    if feedback:
        return amplitude*np.column_stack((1/np.cosh(phase), np.tanh(phase)))
    return amplitude*np.column_stack((np.ones_like(phase), phase))
