"""AIR04. Power-wave scattering between a pair of ideal three-way junctions."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_valve_study import (
    BORE, HZ, PROTOCOL, ValveBore, ValveMeasurement, incident, reference, residuals, score,
)


class ValveSolver:
    implementation_id = 'two-junction-power-wave-valve-v1'

    def junction(self, opening):
        """Port order is main, bypass, slide. Reflect about sqrt(admittance)."""
        require(0 <= opening <= 1, 'Valve opening outside unit interval')
        root = np.sqrt([1., 1-opening, opening])
        return np.outer(root, root) - np.eye(3)

    def solve(self, bore: ValveBore, opening):
        k = 2*np.pi*HZ/344
        junction = self.junction(opening)
        transmit = junction[1:, 0]
        returns = junction[1:, 1:]
        # From the split to the merge and back. The main ports are matched
        # locally. The foot reflection travels down the tail and back.
        foot = -.8*np.exp(-2j*k*bore.tail_m)
        path = np.exp(-1j*k[:, None]*np.array([bore.bypass_m, bore.slide_m]))
        merge = returns + foot[:, None, None]*np.outer(transmit, transmit)
        loop = path[:, :, None]*merge*path[:, None, :]
        # Sum all repeated reflections by solving for outgoing branch waves.
        rhs = np.broadcast_to(transmit, (len(k), 2))
        out = np.linalg.solve(np.eye(2)-returns @ loop, rhs[..., None])
        reflected = ((loop @ out)[..., 0] @ transmit)*np.exp(-2j*k*bore.lead_m)
        return bore.endpoint(bore.bypass_m).impedance*(1+reflected)/(1-reflected)


class ValveTrial:
    def __init__(self, measurement: ValveMeasurement, solver: ValveSolver):
        self.measurement = measurement
        self.solver = solver

    def compare(self, raw):
        baseline = json.loads(raw)
        require(baseline == self.measurement.baseline(), 'Incompatible AIR04 baseline')
        cases = []
        for row in baseline['cases']:
            v = row['opening']
            waves = incident(v)
            outputs = waves @ self.solver.junction(v)[:, 1:].T
            residual = residuals(waves, outputs)
            candidate = score(self.solver.solve(BORE, v), reference(BORE, v))
            delta = {key: candidate[key]-row['control'][key] for key in ('relative_l2', 'peak_mae_hz')}
            passed = (max(residual) <= PROTOCOL['max_residual']
                      and candidate['relative_l2'] <= PROTOCOL['max_relative_l2']
                      and candidate['peaks_hz'] == row['reference_hz'])
            cases.append(dict(before=row, candidate=candidate, residuals=residual,
                              residual_delta=(np.array(residual)-row['residuals']).tolist(),
                              delta=delta, passed=passed))
        interior = cases[1:-1]
        before = float(np.mean([c['before']['control']['peak_mae_hz'] for c in interior]))
        after = float(np.mean([c['candidate']['peak_mae_hz'] for c in interior]))
        passed = after < before and all(c['passed'] for c in cases)
        return dict(protocol=PROTOCOL, implementation=self.solver.implementation_id,
                    baseline_sha256=sha256(raw).hexdigest(), cases=cases,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    interior_mae_before_hz=before, interior_mae_after_hz=after,
                    verdict='verified' if passed else 'refuted')
