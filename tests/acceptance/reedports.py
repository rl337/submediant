"""Check conversion topology and separate flow observations against frozen algebra."""
import json
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from submediant.air_supply import TonguePair
from submediant.component_model import require
from submediant.reed_ports import AirCell, CapacitivePickup, ReedPorts


def targets():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/reedports/targets.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            '864268387b779376dfebeb7410de0c4cc3e5597be2e477f362355ecd6a41b8cc',
            'Changed reed references')
    return {k: np.asarray(v) for k, v in json.loads(raw).items()}


def tongue():
    return TonguePair(50e-6, .015, .0024, -250e-6, 280., 335., 12e-6, 100., 40., 2400.)


OBSERVATIONS = {
    'pickup_products': ('error', 'solo', 'local', 'shared'),
    'slot_flow': ('error', 'balance', 'diversion', 'loading'),
    'supply_ramps': ('lag_error', 'start_error', 'lag_shift', 'start_shift', 'delay'),
}


class ReedportsActions:
    def __init__(self, pickup: CapacitivePickup, ports: ReedPorts):
        self.pickup, self.ports = pickup, ports

    def pickup_products(self):
        observations, solos = [], []
        wave = np.sin(2*np.pi*np.outer([211, 293], np.arange(24000)/24000))
        for levels in ((.15, .1), (.1, .2)):
            x = np.array(levels)[:, None]*wave
            for row in x:
                solos.append(abs(self.pickup.charge([row], shared=False)
                                 - self.pickup.charge([row], shared=True)).max())
            pair = [self.pickup.charge(x, shared=s) for s in (False, True)]
            observations.append(abs(np.fft.rfft(pair)[:, [211,293,82,504,422,586]])/12000)
        lines = np.array(observations)
        return dict(error=abs(lines-targets()['pickup']).max(), solo=max(solos),
                    local=lines[:, 0, 2:4].max(), shared=lines[:, 1, 2:4].min())

    def slot_flow(self):
        cases = product((2e6, 4e6), (140, 260, 350, 560))
        rows, residual = [], []
        for resistance, hz in cases:
            port = self.ports.slot(tongue(), 600., AirCell(5e-10, 1200., resistance), hz)
            rows.append((port.inlet_m3_s, port.pipe_pa, port.slot_m3_s))
            residual.append(abs(port.inlet_m3_s-port.slot_m3_s-2j*np.pi*hz*5e-10*port.pipe_pa))
        table = targets()['slot']
        target = table[..., 0]+1j*table[..., 1]
        flow, pressure, slot = np.array(rows).T
        return dict(error=abs(rows/target-1).max(), balance=max(residual),
                    diversion=abs(slot/flow-1).max(), loading=abs(pressure[4:]/pressure[:4]-1).max())

    def supply_ramps(self):
        rows = []
        pair = tongue()
        for mass, compliance in product((1800., 3000.), (7e-12, 56e-12)):
            cell = AirCell(compliance, mass, 0.)
            states = [self.ports.supply(pair, p, cell) for p in range(10, 1001, 10)]
            lag = -np.angle(states[59].response(240.)[3], deg=True)
            growth = np.maximum(0., [state.growth(pair.blow_hz) for state in states])
            integrated = np.cumsum((growth[:-1]+growth[1:])/2)/99
            starts = [20+10*np.searchsorted(integrated*duration, 1.) for duration in (.4, 2.)]
            require(max(starts) <= 1000, 'No onset within pressure ramp')
            rows.append([lag, *starts])
        table = np.array(rows).reshape(2, 2, 3)
        lag = table[:, :, 0]
        start = table[:, :, 1:]
        errors = abs(rows-targets()['cell'])
        return dict(lag_error=errors[:, 0].max(), start_error=errors[:, 1:].max(),
                    lag_shift=min(abs((np.diff(lag, axis=i)+180)%360-180).max() for i in (0, 1)),
                    start_shift=min(abs(np.diff(start, axis=i)).max() for i in (0, 1)),
                    delay=(start[..., 0]-start[..., 1]).min())
