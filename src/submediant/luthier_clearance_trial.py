"""AIR06. Resolve side clearance numerically and couple a second moving tongue."""
from hashlib import sha256
import json
from math import log2, sqrt, tau
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_clearance_study import (
    CASES, K, L, M, PROTOCOL, Q, S, W, ClearanceMeasurement, Slot, active_mode, observe,
)


class ClearanceSolver:
    implementation_id = 'free-tongue-state-v1'
    # Transform Gauss nodes to the fraction of vibrating length.
    nodes, weights = np.polynomial.legendre.leggauss(32)
    position = (nodes+1)/2

    def aperture(self, g, z):
        tip = np.hypot(g, z)
        sides = np.hypot(g, self.position*z)
        area = W*tip + L*np.dot(self.weights, sides)
        slope = W*z/tip + L*np.dot(self.weights, self.position**2*z/sides)
        return float(area), float(slope)

    def mode(self, slot: Slot, pressure, load):
        a, slope = self.aperture(slot.clearance_um*1e-6, slot.displacement(pressure))
        speed = sqrt(2*pressure/1.2)
        # State x, x', y, y', duct flow. Eliminate instantaneous plate pressure.
        p = (1.2*speed/a)*np.array([-slope*speed, -S, 0, -load*S, 1])
        matrix = np.zeros((5, 5))
        for i, hz, fraction in ((0, slot.active_hz, 1.), (2, slot.passive_hz, load)):
            w = tau*hz
            matrix[i, i+1] = 1
            matrix[i+1, i:i+2] = [-w*w, -w/Q]
            matrix[i+1] += p*(fraction*S*w*w/K)
        matrix[4] = -p/M
        return active_mode(np.linalg.eigvals(matrix), slot)


class ClearanceTrial:
    def __init__(self, measurement: ClearanceMeasurement, solver: ClearanceSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence: bytes):
        b = json.loads(evidence)
        require(b == self.measurement.baseline(), 'Incompatible AIR06 evidence')
        static, rows = [], []
        for r in b['static']:
            pressure = r['pressure_pa']
            a, _ = self.solver.aperture(r['clearance_um']*1e-6, r['offset_um']*1e-6)
            flow = a*np.sign(pressure)*sqrt(2*abs(pressure)/1.2)
            error = float(abs(flow/r['target_m3_s']-1))
            static.append(dict(**r, observed_m3_s=float(flow), relative_error=error,
                               delta_m3_s=float(flow-r['tip_m3_s']), passed=error <= 1e-8))
        for slot, before in zip(CASES, b['cases'], strict=True):
            target = before['target']
            isolated = observe(slot, self.solver.mode, False)
            paired = observe(slot, self.solver.mode, True)
            previous = abs(before['tip']['onset_pa']-target['onset_pa'])
            onset = abs(isolated['onset_pa']-target['onset_pa'])
            span = abs(paired['span_cents']-target['span_cents'])
            tuning = abs(1200*log2(paired['hz'][0]/isolated['hz'][0]))
            passed = (onset < previous and onset <= 1 and span < target['span_cents']
                      and span <= .001 and tuning <= .001)
            rows.append(dict(before=before, isolated=isolated, paired=paired,
                             threshold_delta_pa=onset-previous, span_error_cents=span,
                             span_error_delta_cents=span-target['span_cents'],
                             zero_load_error_cents=tuning, passed=passed))
        return dict(protocol=PROTOCOL, implementation=self.solver.implementation_id,
                    baseline_sha256=sha256(evidence).hexdigest(), cases=rows, static=static,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in rows+static) else 'refuted')
