"""XA21. Reconstruct energy on both grids and isolate the crossing shifts."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_residual_study import PROTOCOL, ResidualMeasurement


class ResidualMixer:
    def energy(self, dry, direct, cross):
        return dry+direct+cross


class ResidualTrial:
    def __init__(self, measurement: ResidualMeasurement, mixer: ResidualMixer):
        self.measurement, self.mixer = measurement, mixer

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'XA21 baseline mismatch')
        cases = before['cases']
        threshold = PROTOCOL['threshold']
        for case in cases:
            for row in case['windows']:
                energy = self.mixer.energy(row['dry'],row['direct'],row['cross'])
                error = abs(energy-row['target'])
                target = row['target']>threshold
                row.update(after=energy, after_error=error, reduction=row['error']-error,
                           initial_miss=(row['separate']>threshold)!=target,
                           passed=error<=PROTOCOL['normalized_energy_limit'] and (energy>threshold)==target)
            case['direct_frames'] = [b-a for a,b in zip(case['dry'],case['separate'],strict=True)]
            case['cross_frames'] = [b-a for a,b in zip(case['separate'],case['wet'],strict=True)]
        groups = []
        for shift in PROTOCOL['shifts']:
            rows = [r for c in cases for r in c['windows'] if r['shift']==shift]
            initial = sum(r['error'] for r in rows)
            final = sum(r['after_error'] for r in rows)
            positive = sum(r['cross']>0 for r in rows)
            negative = sum(r['cross']<0 for r in rows)
            ok = initial>final and min(positive,negative)>0 and all(r['passed'] for r in rows)
            groups.append(dict(shift=shift, previous=initial, current=final, positive=positive,
                               negative=negative, initial_misses=sum(r['initial_miss'] for r in rows),
                               passed=ok))
        largest = max(abs(c['cross_frames'][1]) for c in cases)
        passed = largest>PROTOCOL['minimum_shift_frames'] and all(g['passed'] for g in groups)
        return dict(before, groups=groups, largest_frames=largest,
                    implementation=type(self.mixer).__qualname__, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if passed else 'refuted')
