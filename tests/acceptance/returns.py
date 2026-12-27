"""Independent displacement reference and measured velocity and contact probes."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require


def drive(ramp, refinement=1):
    time = np.arange(640*refinement)/refinement
    return .10-.46*np.clip((time-320)/ramp, 0, 1), .16*(time < 480)


def crossing(relative, refinement=1):
    start = 320*refinement
    indices = np.flatnonzero(relative[start:480*refinement] < -1e-8)
    require(indices.size > 0, 'No reverse slip')
    return indices[0]/refinement


def grid(position, ramp, refinement, torsion, local=0.):
    """Fixed ends, centered velocity, unit Courant number on each spatial grid.

    Store displacement divided by dt. Apply the same force to each field,
    with the second field expressed in surface displacement rather than angle.
    """
    speed, normal = drive(ramp, refinement)
    grids = [(80, .4)]
    if torsion:
        grids.append((20, 1.25))
    rows = []
    for count, impedance in grids:
        nodes = count*refinement
        rows.append((np.zeros((3, nodes+1)), int(nodes*position), impedance))
    forces, relative = np.zeros((2, len(speed)))
    for i, (v, load) in enumerate(zip(speed, normal)):
        a, b, c = (i-1) % 3, i % 3, (i+1) % 3
        free, mobility = 0., local
        for q, center, z in rows:
            q[c, 1:-1] = q[b, :-2]+q[b, 2:]-q[a, 1:-1]
            free += (q[c, center]-q[a, center])/2
            mobility += .5/z
        forces[i] = max(-.8*load, min(.8*load, (v-free)/mobility))
        relative[i] = v-local*forces[i]
        for q, center, z in rows:
            q[c, center] += forces[i]/z
            relative[i] -= (q[c, center]-q[a, center])/2
    return forces, relative


def capture():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/returns/bridge.bin').read_bytes()
    require(sha256(raw).hexdigest() == '29665aa4affdc8f14509b90915de07a6c18ea71d8a007e9f79f884e57f47b802', 'Changed pressure target')
    bank = np.frombuffer(raw, dtype=[('wave', '<f4'), ('stick', 'u1')]).reshape(8, 1000)
    require(np.isfinite(bank['wave']).all() and bank['stick'].max() == 1, 'Invalid pressure bank')
    return bank


def duration(mask):
    edges = np.diff(np.r_[0, mask[100:], 0].astype(int))
    runs = np.flatnonzero(edges == -1)-np.flatnonzero(edges == 1)
    return int(runs.sum()), int(runs.max(initial=0))


def distance(signal, target):
    return np.linalg.norm(signal-target)/np.linalg.norm(target)
