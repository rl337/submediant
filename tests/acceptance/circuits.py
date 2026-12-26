"""Read synchronized isolated circuit probes and test controls before comparison."""
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path

import numpy as np

from submediant.component_model import require


REFERENCE = Path(__file__).resolve().parents[1]/'fixtures'/'circuits'/'reference.txt'
DIGEST = '55d680416cbe029669e4ba36ac7166bf4e6298651c7f3443ad337924d3d52d20'
NODES = (0, 16, 63, 64, 95, 191, 255, 384, 512, 640, 767, 895, 959, 1023)
ORDERS = tuple(''.join(p) for p in permutations('012'))
PULSES = tuple(product((3, 11, 23), (-.375, .625)))


def capture():
    raw = REFERENCE.read_bytes()
    require(sha256(raw).hexdigest() == DIGEST, 'Changed circuit evidence')
    result = {}
    for line in raw.decode('ascii').splitlines():
        name, *fields = line.split()
        width = {'port': 5, 'scan': 9, 'hat': 4}[name]
        key = (name, *fields[:-width])
        values = np.asarray(fields[-width:], dtype=float)
        require(key not in result and np.isfinite(values).all(), 'Duplicate or invalid circuit evidence')
        result[key] = values

    def row(name, *args):
        return result[name, *map(str, args)]

    ports = np.array([[[[row('port', i, mode, order, frame) for frame in range(8)]
                        for mode in range(3)] for order in ORDERS] for i in range(2)])
    scan = np.array([[row('scan', index, channel) for channel in range(2)] for index in NODES])
    columns = np.array([row('hat', i, 0, '0.000', 0, 0) for i in range(4)])
    hits = [np.array([[row('hat', -1, gap, pulse, kind, frame) for frame in range(gap+16)]
                      for kind in range(3)]) for gap, pulse in PULSES]
    require(len(result) == 288+28+4+sum(3*(gap+16) for gap, _ in PULSES), 'Extra evidence')
    return ports, scan, columns, hits


def port_controls(ports):
    immediate, refreshed, stale = np.moveaxis(ports, 2, 0)
    resistance = 1/(2*48000*1e-8)
    voltage = resistance/(3000+resistance)
    initial = np.array([3000, 3000+resistance, 2*voltage, 0, .5e-8*voltage**2])
    tolerance = np.array([1e-9, 1e-9, 1e-12, 1e-12, 1e-19])
    require((abs(immediate[:, :, 0]-initial) <= tolerance).all(), 'Incorrect initial charge')
    require((abs(immediate-refreshed) <= tolerance).all(), 'Invalid deferred reference')
    require((abs(immediate-immediate[:, :1]) <= tolerance).all(), 'Unstable update ordering')
    delta = abs(immediate-stale).max(axis=2)
    return dict(stale_ohm=delta[:, :, 1].min(), stale_v=delta[:, :, 2].min())


def scanner_controls(scan):
    order = np.array(NODES) % 2
    miss = abs(scan[:, 0]-scan[:, 1])
    return dict(channel_miss=min(miss[order == group].max() for group in (0, 1)),
                sum_error=abs(scan.sum(axis=2)-1).max())


def hit_controls(hits):
    delta = np.array([abs(pair[gap:]-second[gap:]).max(axis=0)
                      for (gap, _), (pair, _, second) in zip(PULSES, hits, strict=True)])
    return dict(linearity_v=max(abs(pair-first-second).max() for pair, first, second in hits),
                reset_state_v=delta[:, :3].max(axis=1).min(), reset_output_v=delta[:, 3].min())
