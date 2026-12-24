"""L2-B01. Sparse bridge attachment inspired by Resonant Grand's physical pins."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_bridge import BridgeAssembler
from .luthier_pin_study import PinMeasurement, PROTOCOL


class MomentBridge(BridgeAssembler):
    """Fit nonnegative nodal masses to the 64-pin moments, interpolate each axis."""
    implementation_id = 'submediant.cubic-bridge-moments-v1'

    def pin_masses(self, board):
        if board.pins == 64:
            return super().pin_masses(board)
        x = np.linspace(-1.,1.,board.pins)
        dense = np.linspace(-1.,1.,64)
        degree = min(6,board.pins-1)
        target = np.vander(dense,degree+1).mean(axis=0)
        weights = np.linalg.lstsq(np.vander(x,degree+1).T,target,rcond=None)[0]
        require(min(weights)>=0, 'Negative bridge quadrature mass')
        return weights*board.bridge_kg

    def attachment(self, pins, position):
        if len(pins)<4:
            return super().attachment(pins,position)
        t = position*(len(pins)-1)
        start = min(max(0,int(t)-1),len(pins)-4)
        x = t-start
        # Four-point Lagrange basis on the chosen local stencil.
        weights = [-(x-1)*(x-2)*(x-3)/6, x*(x-2)*(x-3)/2,
                   -x*(x-1)*(x-3)/2, x*(x-1)*(x-2)/6]
        return np.tensordot(weights,pins[start:start+4],axes=1)


class PinTrial:
    def __init__(self, measurement: PinMeasurement, candidate: MomentBridge):
        self.measurement,self.candidate = measurement,candidate

    def compare(self, evidence: bytes):
        baseline = json.loads(evidence)
        require(baseline == self.measurement.baseline(), 'Inconclusive. Pin baseline mismatch')
        trial = self.measurement.measure(self.candidate)
        rows = []
        for old,new in zip(baseline['cases'],trial['cases'],strict=True):
            require(old['inputs']==new['inputs'] and old['reference_sha256']==new['reference_sha256'],
                    'Inconclusive. Reference changed')
            passed = (new['relative_error'] <= PROTOCOL['max_ratio']*old['relative_error']
                      and new['phase_rms_deg'] <= PROTOCOL['max_ratio']*old['phase_rms_deg']
                      and new['phase_rms_deg'] < PROTOCOL['phase_limit_deg'])
            rows.append(dict(before=old,after=new,passed=passed,
                             error_delta=new['relative_error']-old['relative_error'],
                             phase_delta_deg=new['phase_rms_deg']-old['phase_rms_deg']))
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=trial['implementation'],cases=rows,
                    verdict='verified' if all(row['passed'] for row in rows) else 'refuted')
