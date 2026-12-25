"""STR07. Preserve independent coordinates and account for pedal work."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_bridge import BridgeSolver
from .luthier_harp_study import (HarpMeasurement, HarpString, PROTOCOL, measure_pair,
                                 reference, score, static_trace)


class HarpAction:
    implementation_id = 'submediant.independent-harp-midpoint-v1'

    def __init__(self, solver: BridgeSolver):
        self.solver = solver

    def pair(self, detuning_hz):
        p = PROTOCOL
        gains = []
        for hz in (p['pair_hz'], p['pair_hz']+detuning_hz):
            x, v = static_trace(self.solver, hz, p['pair_seconds']*RATE,
                                [p['displacement_m'], 0.]).T
            gains.append(x-1j*v/(2*np.pi*hz))
        return abs(gains[0]+gains[1])/(2*p['displacement_m'])

    def selects(self, string: HarpString):
        return string.discs and string.index % 7 == PROTOCOL['pedal_letter']

    def pedal(self, string: HarpString):
        p = PROTOCOL
        lead, n = p['lead_frames'], p['travel_frames']
        start = [p['displacement_m'], 0.]
        if not self.selects(string):
            return static_trace(self.solver, string.hz, lead+n+p['settled_frames'], start)[lead:], 0.
        x, v = static_trace(self.solver, string.hz, lead, start)[-1]
        initial = previous = (2*np.pi*string.hz)**2
        hz = string.hz*2**(p['change_cents']/1200)
        final = (2*np.pi*hz)**2
        work = 0.
        state = np.empty((n, 2))
        for i in range(n):
            state[i] = x, v
            # Midpoint stiffness held for one sample. At each switch x and v
            # remain continuous. The spring potential changes at fixed x.
            current = initial+(final-initial)*(i+.5)/n
            work += (current-previous)*x*x/2
            previous = current
            omega = np.sqrt(current)
            c, s = np.cos(omega/RATE), np.sin(omega/RATE)
            x, v = c*x+s*v/omega, c*v-s*omega*x
        work += (final-previous)*x*x/2
        tail = static_trace(self.solver, hz, p['settled_frames'], [x, v])
        return np.vstack((state, tail)), work*p['modal_mass_kg']


class HarpTrial:
    def __init__(self, measurement: HarpMeasurement, action: HarpAction):
        self.measurement = measurement
        self.action = action

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. Harp replay mismatch')
        p = PROTOCOL
        pairs, pedal = [], []
        for old in before['pairs']:
            d = old['detuning_hz']
            envelope = self.action.pair(d)
            result = measure_pair(envelope)
            nulls = [float(envelope[round(t*RATE)]) for t in result['minima_s']]
            if d:
                passed = (len(nulls) == 4 and max(nulls) < p['max_null_fraction']
                          and all(abs(dt-.5) <= p['max_spacing_error_s'] for dt in result['spacing_s']))
            else:
                passed = result['max_unison_error'] <= p['unison_tolerance']
            pairs.append(dict(before=old, observed=result, nulls=nulls, passed=passed,
                              min_gain_delta=result['min_gain']-old['control']['min_gain']))
        for old in before['pedal']:
            string = HarpString(**old['string'])
            target = old['target_hz']
            expected = reference(string, target)
            trace, work = self.action.pedal(string)
            result = score(string, target, expected, trace, work)
            lead = p['lead_frames']
            free = self.measurement.unchanged(string.hz, lead+len(trace)-1)[lead:]
            unchanged = np.array_equal(free, trace)
            mass = p['modal_mass_kg']
            initial = mass*(2*np.pi*string.hz*p['displacement_m'])**2/2
            x, v = trace[p['travel_frames']]
            final = mass*((2*np.pi*target*x)**2+v*v)/2
            residual = float(abs(final-initial-work)/initial)
            passed = (abs(result['error_cents']) <= p['max_cents']
                      and (old['eligible'] or unchanged)
                      and result['state_error'] < p['max_state_error']
                      and residual <= p['max_work_residual'])
            pedal.append(dict(before=old, observed=result, unchanged=unchanged,
                              error_delta_cents=result['error_cents']-old['free']['error_cents'],
                              work_residual=residual, passed=passed))
        return dict(protocol=p, baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=self.action.implementation_id, pairs=pairs, pedal=pedal,
                    verdict='verified' if all(r['passed'] for r in pairs+pedal) else 'refuted')
