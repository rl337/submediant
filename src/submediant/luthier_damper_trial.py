"""HIT05. Project a local damper onto all four coordinates together."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bridge import BridgeSolver, MechanicalSystem
from .luthier_damper_study import DamperMeasurement, Pad, PROTOCOL, rates


class DamperSolver:
    def __init__(self, solver: BridgeSolver):
        self.solver = solver

    def solve(self, pad: Pad):
        mass = PROTOCOL['mass_kg']*np.eye(4)
        omega = 2*np.pi*np.array(PROTOCOL['frequencies_hz'])
        resistance = (1-pad.pedal)*PROTOCOL['resistance_ns_m']
        damping = 2*mass*PROTOCOL['free_per_s']+resistance*np.outer(pad.shape,pad.shape)
        body = MechanicalSystem(mass,mass*omega**2,damping,np.eye(4))
        release = np.linalg.matrix_power(self.solver.compile(body).transition,PROTOCOL['frames'])
        return rates(release[:4,4:],release[4:,4:])


class DamperTrial:
    def __init__(self, measurement: DamperMeasurement, solver: DamperSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Damper evidence mismatch')
        cases = []
        for row in base['cases']:
            pad = Pad(**row['pad'])
            new = self.solver.solve(pad)
            target = np.array(row['reference_per_s'])
            old = np.array(row['scalar_per_s'])
            relative = abs(new/target-1)
            reduction = abs(old-target).mean()-abs(new-target).mean()
            gate = reduction>0 if pad.pedal<1 else max(abs(new-old))<=1e-6
            cases.append(dict(before=row, rates_per_s=new.tolist(), delta_per_s=(new-old).tolist(),
                              relative_error=relative.tolist(), mae_reduction_per_s=float(reduction),
                              passed=bool(gate and max(relative)<=.05)))
        return dict(protocol=PROTOCOL, cases=cases, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.solver).__qualname__, bridge=self.solver.solver.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(row['passed'] for row in cases) else 'refuted')
