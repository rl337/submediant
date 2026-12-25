"""AIR05. Resolve local and upstream pressure at fixed control intervals."""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_supply_study import ACTIVE, ONGOING, PROTOCOL, TICK, TOTAL, Supply, SupplyMeasurement, measures


class SupplySolver:
    implementation_id = 'wind-reservoir-rk4-v1'

    def trace(self, s: Supply, demand, shared):
        """Each fully independent circuit has its own continuously open outlet."""
        inputs = [demand] if shared else [0., demand]
        result = []
        for step in inputs:
            upstream, local = 0., 0.
            pressure = [local]

            def rates(a, b, extra):
                feed = s.feed_m3_s_pa*(a-b)
                loss = (extra+ONGOING)*sqrt((s.pressure_pa+b)/s.pressure_pa)-ONGOING
                return (-(s.regulator_m3_s_pa*a + feed)/s.reservoir_m3_pa,
                        (feed-loss)/s.chest_m3_pa)

            for i in range(TOTAL):
                for _ in range(2):
                    dt = TICK/2
                    draw = step if i < ACTIVE else 0.
                    a, b = rates(upstream, local, draw)
                    c, d = rates(upstream+a*dt/2, local+b*dt/2, draw)
                    e, f = rates(upstream+c*dt/2, local+d*dt/2, draw)
                    g, h = rates(upstream+e*dt, local+f*dt, draw)
                    upstream += dt*(a+2*c+2*e+g)/6
                    local += dt*(b+2*d+2*f+h)/6
                pressure.append(local)
            result.append(np.array(pressure))
        return result[0], result[-1]


class SupplyTrial:
    def __init__(self, measurement: SupplyMeasurement, solver: SupplySolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence: bytes):
        baseline = json.loads(evidence)
        require(baseline == self.measurement.baseline(), 'Incompatible AIR05 evidence')
        rows = []
        for before in baseline['cases']:
            s = Supply(**before['supply'])
            shared, _ = self.solver.trace(s, before['extra_m3_s'], True)
            quiet, loaded = self.solver.trace(s, before['extra_m3_s'], False)
            metrics = measures(s, shared)
            trace_error = float(max(abs(shared-before['trace_pa'])))
            target = before['target']
            errors = {k: abs(metrics[k]-target[k]) for k in metrics}
            delta = {k: errors[k]-abs(before['fixed'][k]-target[k]) for k in metrics}
            passed = (trace_error <= .01 and errors['recovery_ms'] <= 1
                      and delta['sag_pa'] < 0 and delta['recovery_ms'] < 0
                      and not np.any(quiet) and np.array_equal(loaded, shared))
            rows.append(dict(supply=before['supply'], extra_m3_s=before['extra_m3_s'],
                             measured=metrics, errors=errors, error_delta=delta, peak_error_pa=trace_error,
                             isolated=measures(s, quiet), partner=measures(s, loaded), passed=passed))
        return dict(protocol=PROTOCOL, implementation=self.solver.implementation_id,
                    baseline_sha256=sha256(evidence).hexdigest(), cases=rows,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
