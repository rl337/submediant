"""HIT01. Opt-in moving-wire contact at the H01 clock."""
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_restrike_study import PROTOCOL, RestrikeMeasurement, WireCrossing, impulse
from .piano_hammer import PianoHammer


class MovingWireContact:
    """Advance felt compression relative to the ringing wire until first separation."""
    implementation_id = 'submediant.moving-wire-midpoint-v1'

    def force(self, hammer: PianoHammer, wire: WireCrossing, velocity: float):
        mass, stiffness = hammer.effective_parameters(wire.hz)
        impedance = hammer.tension_n/(2*hammer.speaking_length(wire.hz)*wire.hz)
        dt = 1/(4*RATE)
        step = 2*math.pi*wire.hz*dt
        speed = .25 + 3.7*velocity
        compression = 0.
        forces = []
        for i in range(4*RATE//70):
            # Superpose the free fundamental and the incremental outgoing waves.
            relative = speed - wire.speed_m_s*math.cos(i*step)
            initial = stiffness*max(0., compression)**hammer.felt_exponent
            mid_speed = speed - .5*dt*initial/mass
            mid_depth = compression + .5*dt*(relative-initial/(2*impedance))
            force = stiffness*max(0., mid_depth)**hammer.felt_exponent
            forces.append(force)
            mid_relative = mid_speed - wire.speed_m_s*math.cos((i+.5)*step)
            compression += dt*(mid_relative-force/(2*impedance))
            speed -= dt*force/mass
            if compression <= 0 and mid_relative < 0:
                break
        return np.pad(forces, (0, -len(forces)%4)).reshape(-1, 4).mean(axis=1)


class RestrikeTrial:
    def __init__(self, measurement: RestrikeMeasurement, candidate: MovingWireContact):
        self.measurement = measurement
        self.candidate = candidate

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. Restrike replay mismatch')
        hammer = PianoHammer()
        rows = []
        for old in before['cases']:
            wire = WireCrossing(**old['wire'])
            resting = self.candidate.force(hammer, WireCrossing(wire.hz, 0.), PROTOCOL['hammer_velocity'])
            parity = sha256(resting.astype('<f8').tobytes()).hexdigest() == old['fresh_sha256']
            force = self.candidate.force(hammer, wire, PROTOCOL['hammer_velocity'])
            result = impulse(force)
            error = abs(result-old['target_ns'])
            relative = error/old['target_ns']
            improved = (old['error_ns'] <= PROTOCOL['reference_tolerance_ns'] or
                        error <= old['error_ns'] * PROTOCOL['max_error_ratio'])
            rows.append(dict(before=old, moving_ns=result, error_ns=error, relative_error=relative,
                             error_delta_ns=error-old['error_ns'], resting_parity=parity,
                             passed=parity and improved and relative <= PROTOCOL['max_relative_error']))
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=self.candidate.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), cases=rows,
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
