"""HIT08. Resolve independent top and bottom edge coordinates by velocity Verlet."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_hats_study import HatsMeasurement, RimPair, PROTOCOL


class MovingRims:
    def impact(self, pair: RimPair):
        top, bottom = 0., pair.gap_m
        v, w = pair.top_speed, pair.bottom_speed
        initial = v*pair.top_kg+w*pair.bottom_kg
        rate = PROTOCOL['rate']
        force = impulse = drift = 0.
        first = duration = None
        for i in range(1, round(PROTOCOL['duration_s']*rate)+1):
            top += (v-.5*force/(rate*pair.top_kg))/rate
            bottom += (w+.5*force/(rate*pair.bottom_kg))/rate
            current = pair.stiffness*max(0., top-bottom)**1.5
            change = (force+current)/(2*rate)
            impulse += change
            v -= change/pair.top_kg
            w += change/pair.bottom_kg
            drift = max(drift, abs(initial-pair.top_kg*v-pair.bottom_kg*w))
            force = current
            if force > 0 and first is None:
                first = i/rate
            if first is not None and force == 0:
                duration = i/rate-first
                break
        return dict(first_s=first, duration_s=duration, impulse_ns=impulse, momentum_error_ns=drift)


class HatsTrial:
    def __init__(self, measurement: HatsMeasurement, solver: MovingRims):
        self.measurement = measurement
        self.solver = solver

    def compare(self, raw):
        baseline = json.loads(raw)
        require(baseline == self.measurement.baseline(), 'HIT08 evidence mismatch')
        rows = []
        for case in baseline['cases']:
            target = case['target']
            result = self.solver.impact(RimPair(**case['pair']))
            error = result['impulse_ns']-target['impulse_ns']
            timing = None
            if target['first_s'] is None:
                passed = result['first_s'] is None and error == 0
            elif result['first_s'] is None or result['duration_s'] is None:
                passed = False
            else:
                timing = result['first_s']-target['first_s']
                passed = (abs(timing) <= PROTOCOL['max_time_s'] and
                          abs(error/target['impulse_ns']) <= PROTOCOL['max_impulse_fraction'])
            rows.append(dict(**case, observed=result, impulse_delta_ns=error, timing_delta_s=timing,
                             passed=passed and result['momentum_error_ns'] <= 1e-12))
        return dict(cases=rows, protocol=PROTOCOL, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.solver).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
