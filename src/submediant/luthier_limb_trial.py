"""MOVE01. Retain viable prefix allocations across absolute-frame blocks."""
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

from .component_model import require
from .luthier_limb_study import Demand, LimbMeasurement, result, unknown


class LimbPlanner:
    """Bounded diagnostic for small, ordered synthetic phrases."""
    implementation_id = 'submediant.limb-frontier-v1'

    def assign(self, tasks: tuple[Demand, ...], block_frames: int):
        require(type(block_frames) is int and block_frames > 0, 'Invalid partition')
        require(all(a.event.frame <= b.event.frame for a,b in zip(tasks, tasks[1:])),
                'Expected ordered events')
        if any(t.reachable is None for t in tasks):
            return unknown()
        frontier = [((), {})]
        for _, block in groupby(tasks, key=lambda t: t.event.frame // block_frames):
            for t in block:
                following = []
                for path, busy in frontier:
                    for limb in t.reachable:
                        if t.required is not None and t.required != limb:
                            continue
                        if busy.get(limb, 0) <= t.event.frame:
                            following.append((path + (limb,), {**busy, limb:t.free_frame}))
                            require(len(following) <= 4096, 'Inconclusive. Assignment budget exceeded')
                if not following:
                    return result([], t.event.id)
                frontier = following
        return result([path for path, _ in frontier])


class LimbTrial:
    def __init__(self, measurement: LimbMeasurement, candidate: LimbPlanner):
        self.measurement, self.candidate = measurement, candidate

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. MOVE01 replay mismatch')
        after = self.measurement.observe(self.candidate)
        recovered, conflicts = [], []
        for old, row in zip(before['cases'], after['cases'], strict=True):
            runs = row['runs']
            require(old == {k:v for k,v in row.items() if k != 'runs'},
                    'Inconclusive. MOVE01 input or reference drift')
            row['passed'] = all(r['preserved'] and r['plan'] == old['reference'] for r in runs)
            plan = runs[0]['plan']
            row['assignment_count_delta'] = len(plan['assignments']) - len(old['greedy']['assignments'])
            if row['passed'] and plan['status'] == 'infeasible' and old['event_valid']:
                conflicts.append(row['name'])
            if row['passed'] and plan['status'] == 'feasible' and old['greedy']['status'] == 'infeasible':
                recovered.append(row['name'])
        passed = all(r['passed'] for r in after['cases']) and conflicts and 'restricted-snare-free' in recovered
        return dict(**after, implementation=self.candidate.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    baseline_sha256=sha256(evidence).hexdigest(), greedy_misses_recovered=recovered,
                    conflicts=conflicts, verdict='verified' if passed else 'refuted')
