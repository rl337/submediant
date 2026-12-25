"""XA23. Retain seed identity and test a derangement at fixed geometry."""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path

from .component_model import require
from .luthier_turbulence_study import PROTOCOL, TurbulenceMeasurement, error


class TurbulenceMeter:
    def signature(self, moments):
        width = PROTOCOL['window_frames']
        return [v for total,power in moments for v in (total/width,sqrt(power/width))]


class TurbulenceTrial:
    def __init__(self, measurement: TurbulenceMeasurement, meter: TurbulenceMeter):
        self.measurement, self.meter = measurement, meter

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw) == before,'XA23 baseline mismatch')
        groups = {}
        for condition in before['conditions']:
            key = condition['grid'],condition['aim_um']
            rows = condition['cases']
            for row,other in zip(rows,rows[1:]+rows[:1],strict=True):
                require(row['seed'] != other['seed'],'Missing shuffled control')
                signature = self.meter.signature(row['moments'])
                after = error(signature,row['target_m_s'])
                shuffled = error(self.meter.signature(other['moments']),row['target_m_s'])
                margin = min(row['left_frames'].values())-PROTOCOL['cutoff_frames']
                passed = (margin>0 and after<=PROTOCOL['max_error_m_s'] and
                          shuffled>PROTOCOL['min_shuffled_error_m_s'])
                row.update(signature_m_s=signature,after_error_m_s=after,
                           reduction_m_s=row['before_error_m_s']-after,margin_frames=margin,
                           shuffled_seed=other['seed'],shuffled_error_m_s=shuffled,passed=passed)
                groups.setdefault(key,[]).append(row)
        summaries = []
        for (grid,aim), rows in groups.items():
            gain = sum(r['reduction_m_s'] for r in rows)
            summaries.append(dict(grid=grid,aim_um=aim,count=len(rows),reduction_m_s=gain,
                                  min_margin_frames=min(r['margin_frames'] for r in rows),
                                  max_error_m_s=max(r['after_error_m_s'] for r in rows),
                                  min_shuffled_error_m_s=min(r['shuffled_error_m_s'] for r in rows),
                                  passed=gain>0 and all(r['passed'] for r in rows)))
        return dict(before,groups=summaries,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.meter).__qualname__,
                    verdict='verified' if all(g['passed'] for g in summaries) else 'refuted')
