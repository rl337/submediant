"""RE06. Allocate increments by available headroom over a known transition."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .guitar_candidate import GuitarPhysicsModel
from .luthier_fade_study import PROTOCOL as CORE05, W01, digest
from .luthier_fault_study import FaultEndpoints
from .luthier_minimax_study import MinimaxMeasurement, PROTOCOL
from .luthier_strings import InstrumentCondition
from .performance_model import Note


class BoundedSwitch:
    def weights(self, distance, cap):
        """Give silent frames priority, then equalize cost on all unsaturated frames."""
        require(len(distance)*cap>=1 and np.all(np.isfinite(distance)) and
                np.all(distance>=0), 'Invalid switching window')
        silent = distance==0
        if silent.sum()*cap>=1:
            steps = silent/silent.sum()
        else:
            steps = silent.astype(float)*cap
            active = ~silent
            while active.any():
                inverse = 1/distance[active]
                steps[active] = (1-steps[~active].sum())*inverse/inverse.sum()
                saturated = active & (steps>cap)
                if not saturated.any():
                    break
                steps[saturated] = cap
                active[saturated] = False
        weights = np.minimum(1., np.cumsum(steps))
        weights[-1] = 1.
        return weights


def capacity(distance, limit, cap):
    """Maximum attainable weight under the prescribed step limit."""
    return sum(cap if cost==0 else min(cap, limit/cost) for cost in distance)


class MinimaxTrial:
    def __init__(self, measurement: MinimaxMeasurement, switch: BoundedSwitch,
                 endpoints: FaultEndpoints):
        self.measurement, self.switch, self.endpoints = measurement, switch, endpoints

    def position(self, row, difference):
        start = row['start']
        window = abs(difference[start+1:start+1+W01['transition_frames']])
        cap, tol = PROTOCOL['max_increment'], PROTOCOL['tolerance_fs']
        weights = self.switch.weights(window,cap)
        steps = np.diff(weights, prepend=0.)
        require(weights.shape==window.shape and weights[-1]==1 and np.all(steps>=0)
                and np.max(steps)<=cap+1e-14, 'Invalid switch trajectory')
        peak = float(np.max(steps*window))
        limit = row['abrupt_fs']*W01['max_ratio']
        available = float(capacity(window,limit,cap))
        feasible = available>=1-1e-12
        consistent = (peak<=limit+tol if feasible else peak>=limit-tol)
        passed = (consistent and peak<=limit and peak<=CORE05['absolute_limit_fs']
                  and peak<=row['step_fs']+tol)
        return dict(before=row, peak_fs=peak, delta_fs=peak-row['step_fs'],
                    capacity=available, feasible=feasible, consistent=consistent,
                    ratio_pass=peak<=limit, passed=passed)

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'RE06 baseline mismatch')
        model = GuitarPhysicsModel()
        rows = []
        for case in before['controls']['cases']:
            string = case['string']
            note = Note('probe',0,W01['duration'],model.tuning[string-1],
                        W01['velocity'],f'string-{string}')

            def render(condition):
                bank = self.endpoints.bank(model,condition)
                return bank.process((note,),{},W01['frames']).outputs['out']

            a = render(InstrumentCondition(seed=case['condition']['seed']))
            b = render(InstrumentCondition(**case['condition']))
            require(digest(a)==case['mint_sha256'] and digest(b)==case['target_sha256'],
                    'RE06 endpoint mismatch')
            positions = [self.position(p,b-a) for p in case['positions']]
            rows.append(dict(case, positions=positions))
        all_rows = [p for r in rows for p in r['positions']]
        passed = (all(p['passed'] for p in all_rows) and
                  min(p['delta_fs'] for p in all_rows)<-PROTOCOL['tolerance_fs'])
        return dict(protocol=PROTOCOL, cases=rows, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.switch).__qualname__,
                    verdict='verified' if passed else 'refuted')
