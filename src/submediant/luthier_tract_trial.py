"""AIR07. Propagate from unit outlet flow, accumulating nasal flow at the junction."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_tract_study import CASES, HZ, PROTOCOL, Tract, TractMeasurement, oral_only, reference, score


class TractSolver:
    implementation_id = 'tract-side-resonator-v1'

    def transfer(self, case: Tract):
        w = 2*np.pi*HZ
        z = case.tube.impedance
        a = w*case.outlet_m/344
        pressure = z*(np.cos(a)/3 + 1j*np.sin(a))
        flow = np.cos(a) + 1j*np.sin(a)/3
        if case.velum_mm2:
            mass = 1.2*case.neck_m*1e6/case.velum_mm2
            stiffness = 1.2*344**2/case.cavity_m3
            flow += pressure/(z/200 + 1j*(w*mass - stiffness/w))
        b = w*case.upstream_m/344
        return 1/(flow*np.cos(b) + 1j*pressure*np.sin(b)/z)


class TractTrial:
    def __init__(self, measurement: TractMeasurement, solver: TractSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw: bytes):
        data = json.loads(raw)
        require(data == self.measurement.baseline(), 'Incompatible AIR07 evidence')
        rows = []
        previous_hz = 0.
        for case, before in zip(CASES, data['cases'], strict=True):
            output = self.solver.transfer(case)
            candidate = score(output, reference(case))
            delta = {key: candidate[key]-before['control'][key]
                     for key in ('min_error_hz', 'relative_l2')}
            passed = candidate['relative_l2'] <= 1e-9
            if case.velum_mm2:
                passed = (passed and candidate['interior'] and candidate['min_error_hz'] <= .25
                          and delta['min_error_hz'] < 0 and candidate['min_hz'] > previous_hz)
                previous_hz = candidate['min_hz']
            else:
                previous_hz = 0.
                passed = passed and score(output, oral_only(case))['relative_l2'] <= 1e-9
            rows.append(dict(before=before, candidate=candidate, delta=delta, passed=passed))
        return dict(protocol=PROTOCOL, cases=rows, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=self.solver.implementation_id,
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
