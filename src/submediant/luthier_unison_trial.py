"""HIT04. Sum passive string velocities at one bridge loss port."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_bridge import BridgeSolver, MechanicalSystem
from .luthier_unison_study import PROTOCOL, UnisonMeasurement, WirePair, energy, launches, summary


class UnisonSolver:
    def __init__(self, solver: BridgeSolver):
        self.solver = solver

    def solve(self, pair: WirePair):
        mass = pair.mass_kg*np.eye(2)
        contact = np.ones((2,1))
        damping = 2*pair.free_per_s*mass+pair.bridge_ns_m*(contact @ contact.T)
        system = MechanicalSystem(mass, mass*pair.omega**2, damping, contact)
        step = self.solver.compile(system).transition
        x = np.vstack((np.zeros((2,3)), launches()))
        history = np.empty((PROTOCOL['frames']+1,4,3))
        for sample in history:
            sample[:] = x
            x = step @ x
        power = pair.bridge_ns_m*history[:,2:].sum(axis=1)**2
        work = (.5*(power[0]+power[-1])+power[1:-1].sum(axis=0))/RATE
        e = energy(pair, history.transpose(1,0,2).reshape(4,-1)).reshape(2,-1,3)
        gain = np.diff(e.sum(axis=0),axis=0).max()/(.5*pair.mass_kg)
        return dict(**summary(pair,history[-1],work), max_gain=float(gain),
                    peak_receiver_j=float(e[1,:,2].max()))


class UnisonTrial:
    def __init__(self, measurement: UnisonMeasurement, solver: UnisonSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Unison evidence mismatch')
        cases = []
        for row in base['cases']:
            pair = WirePair(**row['pair'])
            target = row['target']
            result = self.solver.solve(pair)
            error = result['receiver_fraction']-target['receiver_fraction']
            old = row['independent']['receiver_fraction']-target['receiver_fraction']
            relative = np.array(result['decay_per_s'])/target['decay_per_s']-1
            work = np.subtract(result['bridge_j'],target['bridge_j'])/(.5*pair.mass_kg)
            receiver = abs(error)<abs(old) if pair.bridge_ns_m else result['peak_receiver_j']==0
            passed = (receiver and abs(error)<=.01 and max(abs(relative))<=.05
                      and max(abs(work))<=.001 and result['max_gain']<=1e-10)
            cases.append(dict(before=row, result=result, fraction_error=error,
                              reduction=abs(old)-abs(error), rate_relative=relative.tolist(),
                              work_delta_fraction=work.tolist(), passed=bool(passed)))
        return dict(protocol=PROTOCOL, cases=cases, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.solver).__qualname__, bridge=self.solver.solver.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(row['passed'] for row in cases) else 'refuted')
