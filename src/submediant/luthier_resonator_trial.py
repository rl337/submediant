"""HIT06. Loaded bar and neck represented by native reciprocal mechanical ports."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_bridge import MechanicalSystem
from .luthier_resonator_study import BarTube, PROTOCOL, ResonatorMeasurement, grid, impedance, peaks


class TubeSolver:
    def assemble(self, c: BarTube):
        m = np.diag([c.bar_kg, c.tube_kg])
        k = m @ np.diag((2*np.pi*np.array([c.bar_hz, c.tube_hz]))**2)
        k[0,1] = k[1,0] = -c.spring
        return MechanicalSystem(m, k, m @ np.diag([c.bar_loss_s, c.tube_loss_s]), np.eye(2))


class ResonatorTrial:
    def __init__(self, measurement: ResonatorMeasurement, solver: TubeSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw) == base, 'HIT06 evidence mismatch')
        rows = []
        for row in base['cases']:
            c = BarTube(**row['case'])
            system = self.solver.assemble(c)
            response = np.array([system.mobility(float(f))[0,0] for f in grid()])
            target = impedance(c)[2]
            error = float(np.linalg.norm(response-target)/np.linalg.norm(target))
            observed = peaks(response)
            generator = np.vstack((np.column_stack((np.zeros((2,2)), np.eye(2))),
                                   -np.linalg.solve(system.mass, np.column_stack(
                                       (system.stiffness, system.damping)))))
            roots = sorted((z for z in np.linalg.eigvals(generator) if z.imag>0), key=lambda z: z.imag)
            decay = [-float(z.real) for z in roots]
            def matches(values, reference, limit):
                return len(values) == len(reference) and all(
                    abs(x/y-1) <= limit for x,y in zip(values, reference))
            passed = (matches(observed,row['target_peaks_hz'],PROTOCOL['peak_relative'])
                      and matches(decay,row['target_decay_s_inv'],PROTOCOL['decay_relative'])
                      and error < PROTOCOL['response_relative'] and
                      (not c.coupling or error < row['relative_error']))
            rows.append(dict(before=row, peaks_hz=observed, decay_s_inv=decay, relative_error=error,
                             error_delta=error-row['relative_error'], passed=passed))
        return dict(study=PROTOCOL['id'], solver=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(), cases=rows,
                    verdict='verified' if all(row['passed'] for row in rows) else 'refuted')
