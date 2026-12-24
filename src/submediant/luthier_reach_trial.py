"""MOVE02. Exact integer ceiling for constant-speed motion after recovery."""
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path

from .component_model import require
from .luthier_reach_study import ReachMeasurement


class StraightReach:
    implementation_id = 'submediant.straight-tip-flight-v1'

    def duration(self, offset_mm, rate, speed_mm_s, recovery_frames):
        require(len(offset_mm) == 3 and all(type(x) is int for x in offset_mm),
                'Expected three integer millimetre coordinates')
        require(all(type(n) is int and n > 0 for n in (rate, speed_mm_s, recovery_frames)),
                'Invalid reach limits')
        squared = sum(x*x for x in offset_mm)*rate*rate
        # Least integer f with (f * speed)^2 >= squared, including exact boundaries.
        travel = 0 if not squared else isqrt(squared-1)//speed_mm_s + 1
        return recovery_frames + travel


class ReachTrial:
    def __init__(self, measurement: ReachMeasurement, policy: StraightReach):
        self.measurement, self.policy = measurement, policy

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. MOVE02 replay mismatch')
        after = self.measurement.measure(self.policy)
        early = late = 0
        for old,row in zip(before['cases'],after['cases'],strict=True):
            expected = row['expected_paths']
            prior = old['runs'][0]['assignments']
            early += bool(prior) and not expected
            late += not prior and bool(expected)
            row['baseline_error_frames'] = old['error_frames']
            row['absolute_error_delta_frames'] = abs(row['error_frames']) - abs(old['error_frames'])
            row['passed'] = row['error_frames'] == 0 and all(
                run['assignments'] == expected and run['status'] == ('feasible' if expected else 'infeasible')
                and run['first_conflict'] == (None if expected else 'second') for run in row['runs'])
        passed = early and late and all(row['passed'] for row in after['cases'])
        return dict(**after, implementation=self.policy.implementation_id,
                    baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    baseline_false_acceptances=early, baseline_false_refusals=late,
                    verdict='verified' if passed else 'refuted')
