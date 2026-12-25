"""MOVE15. Observe declared contacts across every gate and block boundary."""
from collections import defaultdict
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path

from .component_model import RATE, require
from .luthier_fretting_study import FrettingMeasurement, Touch, PROTOCOL


class HandSchedule:
    def position(self, c: Touch):
        return (PROTOCOL['scale_m']*(1-2**(-c.fret/12)), (c.string-1)*PROTOCOL['spacing_m'])

    def measure(self, row, block):
        p = PROTOCOL
        contacts = [Touch(**c) for c in row['contacts']]
        gates = row['gates']
        boundaries = sorted(set(range(0,6000,block)) |
                            {x for c in contacts for x in (c.start,c.end)} |
                            {g[k] for g in gates for k in ('start','end')})
        problems = set()
        last = {}
        travel = span = 0.
        overlap = peak = 0
        pressure = math.inf
        for start,end in zip(boundaries,boundaries[1:]):
            active = [c for c in contacts if c.start<=start<c.end]
            groups = defaultdict(list)
            for c in active:
                groups[c.finger].append(c)
            peak = max(peak,len(groups))
            for c,d in combinations(active,2):
                distance = math.dist(self.position(c),self.position(d))
                span = max(span,distance)
                if distance>p['max_span_m']:
                    problems.add('span')
                if c.finger==d.finger and (c.fret!=d.fret or distance>p['max_barre_m']):
                    problems.add('barre')
            for finger,group in groups.items():
                # Only individual contacts shift in this fixture.
                if len(group)==1:
                    c = group[0]
                    prev = last.get(finger)
                    if prev is not None and prev != c:
                        shift = math.dist(self.position(prev),self.position(c))
                        travel = max(travel,shift)
                        if shift*RATE > (c.start-prev.end)*row['speed_m_s']:
                            problems.add('shift')
                    last[finger] = c
            for g in gates:
                if not g['start']<=start<g['end']:
                    continue
                touching = [c for c in active if c.string==g['string'] and c.fret==g['fret']]
                if len(touching)>1:
                    overlap += end-start
                pa = sum(c.force_n/len(groups[c.finger]) for c in touching)/p['area_per_string_m2']
                pressure = min(pressure,pa)
                if not touching:
                    problems.add('gap')
                elif pa<p['min_pressure_pa']:
                    problems.add('pressure')
        return dict(peak_fingers=peak, conflicts=sorted(problems), overlap_frames=overlap,
                    minimum_pa=round(pressure,8), max_span_m=span, max_shift_m=travel)


class FrettingTrial:
    def __init__(self, measurement: FrettingMeasurement, solver: HandSchedule):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence):
        base = self.measurement.baseline()
        require(json.loads(evidence)==base, 'Fretting baseline mismatch')
        results = []
        for row in base['cases']:
            original = json.dumps(row,sort_keys=True)
            checks = [self.solver.measure(row,block) for block in (127,512,6000)]
            require(original == json.dumps(row,sort_keys=True), 'Input changed')
            got, expected = checks[0], row['target']
            errors = {k: got[k]-expected[k] for k in ('max_span_m','max_shift_m')}
            passed = (all(abs(x)<=1e-7 for x in errors.values()) and
                      all(got[k]==expected[k] for k in expected if k not in errors)
                      and all(result==got for result in checks))
            results.append(dict(before=row, observed=got, distance_errors_m=errors, passed=passed))
        return dict(study=PROTOCOL['id'], cases=results, baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    solver=type(self.solver).__qualname__, verdict='verified' if all(r['passed'] for r in results) else 'refuted')
