"""STR04. Resolve bow friction against two returning velocity waves."""
from hashlib import sha256
import json
from math import copysign

import numpy as np

from .component_model import require
from .luthier_slip_study import BowDrive, PROTOCOL, SlipMeasurement, SlipTrace, measure


class ReturningBow:
    implementation_id = 'submediant.two-fixed-reflections-bow-v1'

    def solve(self, drive: BowDrive, period: int):
        p = PROTOCOL
        impedance = p['impedance_ns_m']
        to_bridge = round(period*drive.bridge_fraction/2)
        near, far = 2*to_bridge, period-2*to_bridge
        # Zero padding supplies the initial rest history at negative indices.
        length = period*31
        left = [0.]*(length+period)
        right = [0.]*(length+period)
        force = np.zeros(length)
        slip = np.zeros(length)
        for i in range(length):
            bridge_return = -left[i-near]
            nut_return = -right[i-far]
            required = drive.speed_m_s-bridge_return-nut_return
            launch = 0.
            if i < 30*period:
                launch = required
                if abs(launch)*2*impedance > p['static_coefficient']*drive.normal_n:
                    kinetic = p['sliding_coefficient']*drive.normal_n
                    launch = copysign(kinetic/(2*impedance), required)
            left[i] = nut_return+launch
            right[i] = bridge_return+launch
            force[i] = 2*impedance*launch
            slip[i] = required-launch
        endpoint = np.zeros(length)
        endpoint[to_bridge:] = 2*impedance*np.array(left[:length-to_bridge])
        return SlipTrace(endpoint, slip, force)


def spectral_distance(observation, reference):
    a, b = observation['harmonic_shares'], reference['harmonic_shares']
    if a is None or b is None:
        return None
    return sum(abs(x-y) for x, y in zip(a, b, strict=True))/2


class SlipTrial:
    def __init__(self, measurement: SlipMeasurement, solver: ReturningBow):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. STR04 replay mismatch')
        p = before['protocol']
        period = p['samples_per_period']
        cases = []
        matches = stable = 0
        for row in before['cases']:
            result = measure(self.solver.solve(BowDrive(**row['drive']), period), period)
            target = row['refined']
            match = result['regime'] == target['regime'] if row['stable'] else None
            stable += row['stable']
            matches += bool(match)
            old = spectral_distance(row['prescribed'], target)
            new = spectral_distance(result, target)
            cases.append(dict(before=row, after=result, regime_match=match,
                              bridge_rms_delta_n=result['bridge_rms_n']-target['bridge_rms_n'],
                              prescribed_distance=old, candidate_distance=new,
                              distance_delta=None if None in (old, new) else new-old))
        require(stable >= p['minimum_coverage']*len(cases),
                'Inconclusive. Insufficient refinement-stable cells')
        peak = max(c['after']['lift_peak_n'] for c in cases)
        passed = peak == 0 and matches/stable >= p['minimum_agreement']
        return dict(protocol=p, baseline_sha256=sha256(evidence).hexdigest(),
                    reference=before['reference'], prescribed=before['prescribed'],
                    solver=self.solver.implementation_id, cases=cases,
                    stable=stable, matches=matches, lift_peak_n=peak,
                    verdict='verified' if passed else 'refuted')
