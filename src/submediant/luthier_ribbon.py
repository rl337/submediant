"""Flexible bow ribbon with unilateral ordered string supports."""

import numpy as np

from .bowed_dsp import editorial_controls
from .component_model import identity
from .luthier_equipment import RibbonCompliance, RibbonLoad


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
