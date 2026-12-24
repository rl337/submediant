"""AIR01. Back-propagate pressure and flow from the foot, adding chimney flow."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_holes_study import CASES, HZ, PROTOCOL, FingeredBore, HolesMeasurement, digest, score, target


class HolesSolver:
    implementation_id = 'distributed-chimney-transfer-v1'

    def inlet(self, case, hz, load):
        z = case.tube.impedance
        k = 2*np.pi*hz / 344
        p, u, end = load, 1., case.tube.length_m
        for i in range(len(case.positions_m)-1, -2, -1):
            x = case.positions_m[i] if i >= 0 else 0.
            c, s = np.cos(k*(end-x)), 1j*np.sin(k*(end-x))
            p, u = c*p + z*s*u, s*p/z + c*u
            if i >= 0:
                reflected = np.exp(-2j*k*case.chimney_m) * (-1 if case.opened[i] else 1)
                side_z = 1.2*344 / (np.pi * case.radius_m**2)
                u += p * (1-reflected) / (side_z * (1+reflected))
            end = x
        return p, u

    def solve(self, case):
        p, u = self.inlet(case, HZ, case.tube.impedance/9)
        return p/u


def ideal_checks(solver):
    tube = CASES[0].tube
    plain = FingeredBore(tube, (), ())
    # Offset the grid so ideal poles lie strictly between samples.
    hz = np.arange(20.05, 1300, .25)
    p, u = solver.inlet(plain, hz, 0.)
    checks = []
    for inlet, response, modes in (('closed', p/u, [1,3,5]), ('open', u/p, [2,4,6])):
        a = abs(response)
        observed = hz[1:-1][(a[1:-1] > a[:-2]) & (a[1:-1] > a[2:])][:3]
        require(len(observed) == 3 and np.isfinite(a).all(), 'Invalid ideal control')
        expected = 344*np.array(modes)/(4*tube.length_m)
        checks.append(dict(inlet=inlet, expected_hz=expected.tolist(), observed_hz=observed.tolist(),
                           passed=bool(np.max(abs(observed/expected - 1)) <= .01)))
    return checks


class HolesTrial:
    def __init__(self, measurement: HolesMeasurement, solver: HolesSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        baseline = json.loads(raw)
        require(baseline == json.loads(json.dumps(self.measurement.baseline())),
                'Incompatible AIR01 evidence')
        cases = []
        for case, previous in zip(CASES, baseline['cases']):
            z = self.solver.solve(case)
            candidate = score(z, target(case))
            delta = {key: candidate[key] - previous['baseline'][key]
                     for key in ('first_abs', 'held_mae', 'relative_l2')}
            passed = delta['first_abs'] <= 0 and delta['held_mae'] < 0 and candidate['relative_l2'] <= 1e-9
            cases.append(dict(**previous, candidate=candidate, candidate_sha256=digest(z),
                              delta=delta, passed=passed))
        controls = ideal_checks(self.solver)
        passed = all(c['passed'] for c in cases + controls)
        return dict(protocol=PROTOCOL, implementation=self.solver.implementation_id,
                    baseline_sha256=sha256(raw).hexdigest(), cases=cases, controls=controls,
                    verdict='verified' if passed else 'refuted')
