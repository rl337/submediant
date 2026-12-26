"""Read synchronized isolated circuit probes and test controls before comparison."""
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.circuit_response import CapacitorBank, SeriesCircuit, SeriesLoad, TapScanner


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


OBSERVATIONS = {
    'series_changes': ('cases', 'resistance_ohm', 'wave_v', 'energy_j', 'stale_ohm', 'stale_v'),
    'scanner_grid': ('nodes', 'channel_miss', 'sum_error', 'weight_error'),
    'paired_voltages': ('pairs', 'frames', 'linearity_v', 'reset_state_v', 'reset_output_v',
                        'state_error_v', 'output_error_v'),
}


class CircuitsActions:
    def __init__(self, series: SeriesCircuit, scanner: TapScanner, bank: CapacitorBank):
        self.series, self.scanner, self.bank = series, scanner, bank

    def series_changes(self):
        ports, _, _, _ = capture()
        metrics = port_controls(ports)
        errors = []
        for scenarios, edits in zip(ports, ((2000., 500., 22e-9), (330., 820., 4.7e-9)), strict=True):
            changes = list(zip((0, 1, None), edits, strict=True))
            for target, order in zip(scenarios, ORDERS, strict=True):
                load = SeriesLoad((1000., 2000.), 1e-8)
                previous = 0.
                trace = []
                for frame, drive in enumerate((1., .5, 0., -.375, 0., 0., 0., 0.)):
                    if frame == 3:
                        load = self.series.update(load, [changes[int(k)] for k in order])
                    row = self.series.step(load, 48000, drive, previous)
                    previous = row.incident_v
                    trace.append([row.resistance_ohm, row.impedance_ohm, row.incident_v,
                                  row.reflected_v, row.energy_j])
                errors.append(abs(target[:2]-trace))
        peaks = np.max(errors, axis=(0, 1, 2))
        return dict(metrics, cases=len(errors), resistance_ohm=peaks[:2].max(),
                    wave_v=peaks[2:4].max(), energy_j=peaks[4])

    def scanner_grid(self):
        _, scan, _, _ = capture()
        weights = np.array([self.scanner.weights(9, index/1023) for index in NODES])
        require(weights.shape == scan.shape, 'Incomplete tap bank')
        metrics = scanner_controls(scan)
        return dict(metrics, nodes=len(scan), weight_error=abs(scan-weights).max(),
                    sum_error=max(metrics['sum_error'], abs(weights.sum(axis=2)-1).max()))

    def paired_voltages(self):
        _, _, basis, hits = capture()
        errors = []
        for (gap, pulse), targets in zip(PULSES, hits, strict=True):
            for row, (first, last) in zip(targets, ((1., pulse), (1., 0.), (0., pulse)), strict=True):
                drive = np.zeros(len(row))
                drive[0], drive[gap] = first, last
                trace = self.bank.response(basis.copy(), drive)
                require(trace.shape == row.shape, 'Incomplete circuit measurement')
                errors.append(abs(row-trace))
        delta = np.concatenate(errors)
        return dict(hit_controls(hits), pairs=len(hits), frames=len(delta),
                    state_error_v=delta[:, :3].max(), output_error_v=delta[:, 3].max())
