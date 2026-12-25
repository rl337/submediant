"""Reserve contact and travel separately from authored percussion triggers."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_coordination_study import CoordinationMeasurement, PROTOCOL, schedule
from .luthier_head_study import HeadStrike
from .luthier_head_trial import HeadProjection


class ContactSchedule:
    def __init__(self, projection: HeadProjection):
        self.projection = projection

    def release(self, key, inputs):
        if key=='MOVE08':
            return inputs['dwell']+PROTOCOL['recovery_frames']
        travel = 0 if inputs['linked'] else PROTOCOL['independent_transfer_frames']
        return inputs['dwell']+travel

    def errors(self, calibration, inputs):
        lf, rf, lh, rh = calibration
        return [offset+inputs['clock'] for offset in (lf, rf, lh if inputs['hand']=='LH' else rh)]

    def partials(self, dwell, radius, load):
        touch = self.projection.project(HeadStrike(radius, 0., .05))[:, 0]
        state = self.projection.project(HeadStrike(.45, 0., .05))[:, 0].copy()
        rate = PROTOCOL['intrinsic_rate_per_s']+PROTOCOL['press_rate_per_s']*load*touch**2
        multiplier = np.exp(-rate/RATE)
        for _ in range(120, dwell):
            state *= multiplier
        return (state**2).tolist()


def worst(values, reference):
    return max(abs(a-b) for a,b in zip(values, reference, strict=True))


class CoordinationTrial:
    def __init__(self, measurement: CoordinationMeasurement, solver: ContactSchedule):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'MOVE25 baseline mismatch')
        rows = []
        for row in before['cases']:
            key, inputs, target = row['key'], row['inputs'], row['reference']
            if key=='P45a':
                after = self.solver.partials(**inputs)
                old = worst(row['before'], target)
                new = worst(after, target)
                rows.append(dict(**row, after=after, before_error=old, after_error=new,
                                 error_delta=new-old, before_ok=old<=PROTOCOL['energy_tolerance'],
                                 passed=new<=PROTOCOL['energy_tolerance']))
                continue
            metrics = {}
            if key=='MOVE25':
                errors = self.solver.errors(before['calibration'], inputs)
                tasks = schedule(key, inputs, lags=errors)
                metrics.update(before_errors=[0, 0, 0], predicted_errors=errors,
                               hand_minus_kick=60+errors[2]-errors[1],
                               kick_minus_hat=60+errors[1]-errors[0])
                valid = errors==row['errors']
            else:
                release = self.solver.release(key, inputs)
                tasks = schedule(key, inputs, release)
                overlap = max(0, release-inputs['next_frame'])
                metrics.update(before_free_frame=1, before_overlap=0,
                               predicted_free_frame=release, predicted_overlap=overlap,
                               transfer_frames=release-inputs['dwell'])
                valid = overlap==row['overlap'] and release==row['free_frame']
            runs = [self.measurement.planner.assign(tasks, block) for block in PROTOCOL['blocks']]
            rows.append(dict(**row, **metrics, after=runs[0], invariant=all(r==runs[0] for r in runs),
                             before_ok=row['before']==target, assignment_ok=all(r==target for r in runs),
                             passed=valid and all(r==target for r in runs)))
        groups = {}
        for key in ('MOVE08', 'MOVE11', 'MOVE25', 'P45a'):
            cases = [r for r in rows if r['key']==key]
            old = sum(not r['before_ok'] for r in cases)
            new = sum(not r.get('assignment_ok', r['passed']) for r in cases)
            groups[key] = dict(before_errors=old, after_errors=new, delta=new-old,
                               controls_passed=all(r['passed'] for r in cases))
        verdicts = {key:'verified' if g['controls_passed'] and g['delta']<0 else 'refuted'
                    for key,g in groups.items()}
        if verdicts['P45a']!='verified':
            verdicts['MOVE08'] = 'refuted'
        return dict(before, cases=rows, groups=groups, verdicts=verdicts,
                    verdict='verified' if set(verdicts.values())=={'verified'} else 'refuted',
                    baseline_sha256=sha256(raw).hexdigest(), solver=type(self.solver).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
