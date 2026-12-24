"""HIT02. Symplectic stepping of a mallet against a four-mode contact point."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_mallet_study import MalletImpact, MalletMeasurement, PROTOCOL, ratio_db


class MovingMallet:
    implementation_id = 'submediant.bar-contact-verlet-v1'

    def strike(self, hit: MalletImpact):
        """Integrate modal displacements per unit participation, in metres."""
        p = PROTOCOL
        step = 1./p['candidate_hz']
        weights = hit.participation
        omega2 = hit.omega**2
        position = velocity = np.zeros_like(weights)
        height = compression = 0.
        speed = hit.speed_m_s
        force = 0.
        for index in range(p['candidate_hz']//100):
            # Half kicks on each side of a full free drift.
            half_speed = speed - .5*step*force/p['mallet_kg']
            half_velocity = velocity + .5*step*(force/p['modal_mass_kg'] - omega2*position)
            height += step*half_speed
            next_position = position + step*half_velocity
            gap = height - weights @ next_position
            force = hit.stiffness_n_m15*max(0., gap)**1.5
            speed = half_speed - .5*step*force/p['mallet_kg']
            next_velocity = half_velocity + .5*step*(force/p['modal_mass_kg'] - omega2*next_position)
            if gap <= 0.:
                fraction = compression/(compression-gap)
                q = position + fraction*(next_position-position)
                v = velocity + fraction*(next_velocity-velocity)
                return ratio_db(weights*(v*v + omega2*q*q)), float((index+fraction)*step)
            compression, position, velocity = gap, next_position, next_velocity
        raise ValueError('Inconclusive. Moving mallet failed to separate')


class MalletTrial:
    def __init__(self, measurement: MalletMeasurement, mallet: MovingMallet):
        self.measurement = measurement
        self.mallet = mallet

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. Mallet evidence mismatch')
        rows = []
        for case in before['cases']:
            db, duration = self.mallet.strike(MalletImpact(**case['hit']))
            require(np.isfinite(db) and np.isfinite(duration) and duration > 0,
                    'Inconclusive. Invalid mallet output')
            target = case['target']
            error = abs(db-target['upper_db'])
            timing = abs(duration/target['duration_s']-1)
            passed = (error <= PROTOCOL['max_error_factor']*case['error_db']
                      and timing <= PROTOCOL['max_duration_error'])
            rows.append(dict(before=case, upper_db=db, duration_s=duration,
                             delta_db=db-case['pulse']['upper_db'],
                             error_db=error, error_delta_db=error-case['error_db'],
                             duration_error_fraction=timing, passed=bool(passed)))
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=self.mallet.implementation_id, fits=before['fits'],
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    cases=rows, verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
