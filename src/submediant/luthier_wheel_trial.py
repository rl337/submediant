"""AIR08. Physical addresses select a persistent complex pickup bus."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_wheel_study import (Contact, EDGES, LEAK, PROTOCOL, RATE, WheelMeasurement,
                                  coherent_error, direct, frequency, metrics)


class WheelBank:
    def route(self, contact: Contact):
        wheel = contact.requested
        while wheel < 12:
            wheel += 12
        while wheel > 35:
            wheel -= 12
        # Installation order advances by seven slots in this synthetic bank.
        return wheel, 12 + (wheel-12+7) % 24

    def pickups(self, count):
        steps = np.array([np.exp(2j*np.pi*frequency(w)/RATE) for w in range(12, 36)])
        bus = np.ones((count, len(steps)), complex)
        for i in range(1, count):
            bus[i] = bus[i-1]*steps
        return bus

    def phase_errors(self, common):
        # Integrate speed ripple at sample midpoints. Leakage is disconnected.
        t = (np.arange(RATE-1)+.5)/RATE
        angles = []
        for wheel, local in zip((12, 35), PROTOCOL['local_cycles_hz'], strict=True):
            hz = PROTOCOL['shaft_cycles_hz'] if common else local
            speed = frequency(wheel)+PROTOCOL['ripple_rad']*hz*np.cos(2*np.pi*hz*t)
            angles.append(np.angle(np.exp(2j*np.pi*np.r_[0., np.cumsum(speed)/RATE])))
        return angles


class WheelTrial:
    def __init__(self, measurement: WheelMeasurement, bank: WheelBank):
        self.measurement = measurement
        self.bank = bank

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw) == before, 'AIR08 baseline mismatch')
        bus = self.bank.pickups(max(PROTOCOL['second_gate_samples'])+PROTOCOL['release_after_samples'])
        cases = []
        for row in before['cases']:
            n = row['gate'] + row['age']
            routes = [self.bank.route(Contact(**c)) for c in row['pair']]
            carrier, side = (sum(gain*bus[n, route[k]-12]
                                 for route, gain in zip(routes, (1., .7), strict=True)) for k in (0, 1))
            score = metrics(carrier, LEAK*side, 1.7*direct(row['wheel'], n), 1.7*LEAK*direct(row['donor'], n))
            delta = {key: score[key]-v for key, v in row['control'].items()}
            passed = (routes == [(row['wheel'], row['donor'])]*2 and
                      max(score.values()) < 1e-9 and max(delta.values()) < 0)
            cases.append(dict(before=row, routes=[list(r) for r in routes], score=score,
                              delta=delta, passed=passed))
        edges = [dict(request=c.requested, route=list(self.bank.route(c))) for c in EDGES]
        shaft, local = [coherent_error(self.bank.phase_errors(common)) for common in (True, False)]
        ok = (all(c['passed'] for c in cases) and
              [c['route'][0] for c in edges] == before['edge_wheels']
              and shaft > .999 and abs(local) < .001)
        return dict(protocol=PROTOCOL, implementation=type(self.bank).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(), edges=edges, cases=cases,
                    shaft_correlation=shaft, eccentric_correlation=local,
                    verdict='verified' if ok else 'refuted')
