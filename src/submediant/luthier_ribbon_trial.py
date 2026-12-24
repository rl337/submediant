"""Flexible bow ribbon with unilateral ordered string supports."""
from hashlib import sha256
import json

import numpy as np

from .bowed_dsp import editorial_controls
from .component_model import identity, require
from .luthier_equipment import RibbonCompliance, RibbonLoad
from .luthier_ribbon_study import PROTOCOL, RibbonMeasurement, measure


class FlexibleRibbon(RibbonLoad):
    """Condense ribbon deflection into contact compliance and solve for loads."""
    def __init__(self, compliance: RibbonCompliance):
        self.compliance = compliance
        self.implementation_id = 'submediant.flexible-ribbon-v1:'+identity(compliance)

    def stroke_pressure(self, current, active, frames, definition):
        # With zero gaps the allocation is linear in the common applied load.
        return np.mean([np.clip(editorial_controls(note,frames,definition)[0],.05,1.)
                        for note in active],axis=0)

    def distribute(self, total_n, gaps_m, stiffness_n_m):
        gaps,k = self._supports(total_n,gaps_m,stiffness_n_m)
        if total_n == 0:
            return np.zeros_like(k)
        # C f + gap equals head travel on loaded strings and exceeds it on lifted ones.
        unit = np.eye(len(k))
        slope = np.diff(unit,axis=0)
        c = self.compliance
        ribbon = c.local_n_m*unit+c.neighbor_n_m*(slope.T@slope)
        compliance = np.diag(1/k)+np.linalg.solve(ribbon,unit)
        gaps = gaps-min(gaps)
        active = np.ones(len(k),dtype=bool)
        forces = np.zeros_like(k)
        for _ in range(2*len(k)+1):
            matrix = compliance[np.ix_(active,active)]
            # Solve relative to the lowest active gap for small applied forces.
            offset = min(gaps[active])
            response,bias = np.linalg.solve(matrix,np.column_stack(
                (np.ones(len(matrix)),gaps[active]-offset))).T
            travel = (total_n+bias.sum())/response.sum()
            forces.fill(0.)
            forces[active] = travel*response-bias
            if min(forces) < 0:
                active[forces.argmin()] = False
                continue
            residual = gaps+compliance@forces-offset-travel
            missed = (~active) & (residual < -1e-14)
            if not missed.any():
                return forces
            active[missed] = True
        raise ValueError('Ribbon equilibrium failed to converge')


class RibbonTrial:
    def __init__(self, baseline: RibbonMeasurement, ribbon: RibbonLoad):
        self.baseline, self.ribbon = baseline, ribbon

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.baseline.baseline(), 'Inconclusive. Ribbon replay mismatch')
        rows = []
        for old in before['cases']:
            new = measure(self.ribbon,old['layout'],old['load_n'])
            passed = (new['min_n'] >= 0 and new['balance_n'] <= PROTOCOL['balance_n']
                      and new['error_n'] <= PROTOCOL['max_error_n'] and not new['wrong_contacts'])
            rows.append(dict(before=old,after=new,passed=passed,
                             error_change_n=new['error_n']-old['error_n']))
        initial = sum(row['before']['error_n'] for row in rows)
        final = sum(row['after']['error_n'] for row in rows)
        require(initial > 0, 'Inconclusive. No baseline discrepancy')
        reduction = 1-final/initial
        passed = reduction >= PROTOCOL['reduction'] and all(row['passed'] for row in rows)
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=self.ribbon.implementation_id,cases=rows,reduction=reduction,
                    verdict='verified' if passed else 'refuted')
