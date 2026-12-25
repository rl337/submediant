"""XA20. Locate the first persistent crossing inside a one-sample interval."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_lag_study import LagMeasurement, PROTOCOL


class LagMeter:
    def crossing(self, first, left, right):
        return first-1-left/(right-left)

    def measure(self, case):
        times = {}
        comparisons = []
        for signal, observations in case['signals'].items():
            times[signal] = []
            for row in observations:
                first = row['first']
                t = self.crossing(first,row['left'],row['right'])
                times[signal].append(t)
                comparisons.append(dict(signal=signal, before=row, frame=t,
                                        delta=t-row['coarse'], coarse_error=row['coarse']-first,
                                        error=max(0.,first-1-t,t-first)))
        def offsets(a,b):
            return [x-y for x,y in zip(times[a],times[b],strict=True)]
        return dict(case, times=times, comparisons=comparisons,
                    dry_lag=offsets('dry','pressure'), hiss_lag=offsets('hiss','pressure'),
                    shift=offsets('hiss','dry'))


class LagTrial:
    def __init__(self, measurement: LagMeasurement, meter: LagMeter):
        self.measurement, self.meter = measurement, meter

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'XA20 baseline mismatch')
        controls = [dict(c, error=abs(self.meter.crossing(1,c['left'],c['right'])-c['target']))
                    for c in before['controls']]
        cases = [self.meter.measure(c) for c in before['cases']]
        pairs = [p for c in cases for p in c['comparisons']]
        previous = sum(p['coarse_error'] for p in pairs)
        current = sum(p['error'] for p in pairs)
        shift = max(abs(v) for c in cases for v in c['shift'])
        changes = [max(max(c['dry_lag'])-min(c['dry_lag']) for c in cases if c['edge_mm']==edge)
                   for edge in (6,10)]
        ok = (all(c['error']<=PROTOCOL['control_limit_frames'] for c in controls)
              and current==0 and current<previous and shift>2 and min(changes)>4
              and all(c['pressure_delta_pa']==0 and c['residual_rms']>0 for c in cases))
        return dict(before, cases=cases, controls=controls, previous_error_frames=previous,
                    error_frames=current, max_shift_frames=shift, dry_lag_ranges_frames=changes,
                    baseline_sha256=sha256(raw).hexdigest(), implementation=type(self.meter).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if ok else 'refuted')
