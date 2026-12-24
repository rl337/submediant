"""STR03. Reciprocal transfer of G01 partials through a signed G02 body mode."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_bridge import BridgeSolver, MechanicalSystem
from .luthier_transfer_study import PROTOCOL, TransferMeasurement, errors, trace


class TransferTrial:
    implementation_id = 'submediant.signed-partial-bridge-v1'

    def __init__(self, measurement: TransferMeasurement, solver: BridgeSolver):
        self.measurement,self.solver = measurement,solver

    def assemble(self, parts, body):
        mass = np.diag([p.mass for p in parts]+[body.mass_kg])
        omega = 2*np.pi*np.array([p.hz for p in parts]+[body.hz])
        stiffness = mass*omega**2
        # Bilateral potential -g_i q_i b. MechanicalSystem checks positive
        # definiteness. Only intrinsic string losses enter this assembly.
        for i,p in enumerate(parts):
            stiffness[i,2] = stiffness[2,i] = -p.shear
        damping = mass*np.array([2*p.gamma for p in parts]+[omega[-1]/body.q])
        return MechanicalSystem(mass,stiffness,damping,np.eye(3,2))

    def decay(self, system):
        step = self.solver.compile(system)
        state = step.drive[:,0].copy()
        start = previous = system.energy(state)
        require(start>0,'Inconclusive. Missing impulse energy')
        max_rise = 0.
        for _ in range(PROTOCOL['decay_frames']):
            state = step.transition@state
            current = system.energy(state)
            max_rise = max(max_rise,current-previous)
            previous = current
        return dict(initial_j=start,final_j=previous,max_relative_rise=max_rise/start)

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before==self.measurement.baseline(),'Inconclusive. Transfer replay mismatch')
        p = PROTOCOL
        rows,curves = [],{}
        for old in before['cases']:
            case = old['condition']
            model,parts,rates = self.measurement.fixture(case)
            system = self.assemble(parts,model.bridge_load.modes[0])
            target = np.array(old['reference']['real'])+1j*np.array(old['reference']['imag'])
            values = np.array([system.mobility(h) for h in p['hz']])
            curves[case] = values
            residual = errors(values,target)
            delta = residual-np.array(old['g02_error'])
            reciprocal = float(np.max(abs(values-values.transpose(0,2,1)))/np.max(abs(target)))
            energy = self.decay(system)
            passed = (residual.max()<p['max_error'] and reciprocal<=p['symmetry_relative']
                      and energy['max_relative_rise']<=p['max_energy_rise_relative']
                      and energy['final_j']<=energy['initial_j']
                      and (case=='weak-isolated' or residual.max()<np.max(old['g02_error'])))
            rows.append(dict(condition=case,mobility=trace(values),error=residual.tolist(),
                             error_delta=delta.tolist(),reciprocity=reciprocal,energy=energy,passed=bool(passed)))
            if case=='weak-isolated':
                driver = parts[0]
                resistance = (1/system.mobility(driver.hz)[0,0]).real
                added = resistance/(2*driver.mass)-driver.gamma
                expected = rates[0]-driver.gamma
                require(expected>0,'Inconclusive. Zero weak load')
                weak = dict(added_s=float(added),g02_s=expected,relative_error=float(abs(added/expected-1)))
        normal = curves['normal']
        flip = np.array([[1,-1],[-1,1]])
        signed = float(errors(curves['reversed'],normal*flip).max())
        driver = normal[:,0,0]
        mute = float(max(abs(curves['muted'][:,0,0]-driver))/max(abs(driver)))
        passed = (all(row['passed'] for row in rows) and signed<=p['symmetry_relative']
                  and mute>=p['min_mute_change'] and weak['relative_error']<p['max_weak_rate_relative'])
        return dict(protocol=p,baseline_sha256=sha256(evidence).hexdigest(),implementation=self.implementation_id,
                    solver=self.solver.implementation_id,cases=rows,reversal_error=signed,
                    mute_relative_change=mute,weak=weak,verdict='verified' if passed else 'refuted')
