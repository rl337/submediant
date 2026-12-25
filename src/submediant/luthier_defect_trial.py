"""BODY03. Track a repeating surface coordinate through motion and reversal."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_defect_study import DefectMeasurement, FRAMES, PROTOCOL, SEGMENTS, Surface
from .luthier_fault_study import measure
from .luthier_fault_trial import SmoothSwitch


class SurfaceMotion:
    def travel(self, surface: Surface, block):
        speed = (v for count, v in SEGMENTS for _ in range(count))
        period, mark = surface.spacing_um, surface.mark
        x = 0
        engaged = False
        changes, events = [], []
        for start in range(0, FRAMES, block):
            for frame in range(start+1, min(FRAMES, start+block)+1):
                grip = min(1., frame/1000, (FRAMES-frame)/1000)
                if ((not engaged and grip >= PROTOCOL['press']) or
                        (engaged and grip <= PROTOCOL['release'])):
                    engaged = not engaged
                    changes.append(frame)
                v = next(speed)
                previous, x = x, x+v
                if not engaged or not v:
                    continue
                if v > 0:
                    point = x-(x-mark) % period
                    crossed = previous < point
                else:
                    point = x+(mark-x) % period
                    crossed = point < previous
                if crossed:
                    events.append(dict(frame=frame, position_um=point, direction=1 if v > 0 else -1))
        return dict(changes=changes, events=events)


class DefectTrial:
    def __init__(self, measurement: DefectMeasurement, motion: SurfaceMotion, switch: SmoothSwitch):
        self.measurement = measurement
        self.motion = motion
        self.switch = switch

    def compare(self, raw):
        before = json.loads(raw)
        require(before == self.measurement.baseline(), 'BODY03 evidence mismatch')
        rows = []
        for case in before['cases']:
            surface = Surface(case['seed'])
            runs = [self.motion.travel(surface, b) for b in PROTOCOL['blocks']]
            observed, target = runs[0]['events'], case['target']
            delta = [a['frame']-b['frame'] for a, b in zip(observed, target)]
            passed = (len(target) == len(observed) and runs[0]['changes'] == [600, 11600]
                      and all(run == runs[0] for run in runs)
                      and all(abs(d) <= 1 for d in delta)
                      and all(a['position_um'] == b['position_um'] and a['direction'] == b['direction']
                              and not 5400 < a['frame'] <= 7200 for a, b in zip(observed, target)))
            rows.append(dict(**case, **runs[0], frame_delta=delta, passed=passed))
        switch = measure(self.switch, np.zeros(FRAMES), np.ones(FRAMES))
        change = switch['step_fs']-before['abrupt']['step_fs']
        passed = (all(r['passed'] for r in rows) and switch['step_fs'] <= PROTOCOL['max_step_fs']
                  and change < 0 and switch['endpoints'] and switch['monotone'])
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.motion).__qualname__, switch=self.switch.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), cases=rows,
                    transition=switch, step_delta_fs=change, verdict='verified' if passed else 'refuted')
