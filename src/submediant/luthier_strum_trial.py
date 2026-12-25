"""MOVE13 and MOVE14. Sample a moving hand and propagate one compliant pick."""
from hashlib import sha256
import json
from math import exp, expm1
from pathlib import Path

from scipy.optimize import brentq

from .component_model import RATE, require
from .luthier_strum_study import PROTOCOL, StrumMeasurement, equal_work


class StrumSolver:
    def position(self, distance_m, length_m):
        return distance_m/length_m

    def recover(self, bend_m, gap_s):
        return bend_m*exp(-PROTOCOL['pick_n_m']*gap_s/PROTOCOL['drag_ns_m'])

    def sweep(self, attacks):
        """Solve for first touch, then integrate the loaded linear ramp exactly."""
        p = PROTOCOL
        v, drag, pick = p['speed_m_s'], p['drag_ns_m'], p['pick_n_m']
        duration, x = p['contact_frames']/RATE, p['position']
        bend, end = 0., 0.
        impulses = []
        for row in attacks:
            start = row['frame']/RATE
            require(start >= end, 'Overlapping strum contacts')
            initial = self.recover(bend, start-end)
            touch = brentq(lambda t: v*t-initial*exp(-pick*t/drag), 0., duration, xtol=1e-15)
            string = row['tension_n']/(row['length_m']*x*(1-x))
            total = string+pick
            tau = drag/total
            slope = v*pick/total
            intercept = slope*touch+v*tau*string/total
            dt = duration-touch
            # Deflection from first touch is slope*t + intercept*(1-exp(-t/tau)).
            transient = -expm1(-dt/tau)
            bend = v*duration-(slope*dt+intercept*transient)
            impulses.append(string*(slope*dt**2/2+intercept*(dt-tau*transient)))
            end = start+duration
        return impulses


def error(a, b):
    return sum(abs(x-y) for x, y in zip(a['displacement_m'], b['displacement_m'], strict=True))


class StrumTrial:
    def __init__(self, measurement: StrumMeasurement, solver: StrumSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        before = json.loads(raw)
        require(before==self.measurement.baseline(), 'Strum baseline mismatch')
        p = PROTOCOL
        hands = []
        for index, row in enumerate(before['hands']):
            position = self.solver.position(row['distance_m'], row['length_m'])
            sample = self.measurement.sample(position)[index]
            result = equal_work(sample['observed'], row['stiffness_n_m'])
            change = {k:error(result, row['target'])-error(row[k], row['target'])
                      for k in ('saddle', 'following')}
            passed = (error(result, row['target']) <= p['max_displacement_error_m'] and
                      abs(result['displacement_m'][row['null']-1]) <= p['max_displacement_error_m'] and
                      abs(result['work_j']-p['work_j']) <= p['max_work_error_j'])
            hands.append(dict(row, result=result, delta_error_m=change, passed=passed))
        moving = all(r['passed'] for r in hands) and all(
            sum(r['delta_error_m'][k] for r in hands)<0 for k in ('saddle', 'following'))
        cases = []
        for case in before['cases']:
            pair = []
            for row in case['pair']:
                result = self.solver.sweep(row['attacks'])
                delta = [a-b for a,b in zip(result, row['reset_ns'], strict=True)]
                worst = max(abs(a-b) for a,b in zip(result, row['target_ns'], strict=True))
                pair.append(dict(row, result_ns=result, delta_ns=delta, max_error_ns=worst,
                                 passed=max(worst, abs(delta[0])) <= p['max_impulse_error_ns']))
            low, high = pair
            change = high['result_ns'][1]-low['result_ns'][1]
            passed = (all(r['passed'] for r in pair) and high['reset_ns'][1]==low['reset_ns'][1]
                      and abs(change) >= p['min_next_change_ns'])
            cases.append(dict(case, pair=pair, next_change_ns=change, passed=passed))
        verdicts = {key:'verified' if passed else 'refuted'
                    for key, passed in [('MOVE13', moving), ('MOVE14', all(r['passed'] for r in cases))]}
        return dict(protocol=p, hands=hands, cases=cases, solver=type(self.solver).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    baseline_sha256=sha256(raw).hexdigest(), verdicts=verdicts,
                    verdict='verified' if moving and all(r['passed'] for r in cases) else 'refuted')
