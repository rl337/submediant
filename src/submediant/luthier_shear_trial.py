"""STR06. Quasistatic hair springs with conserved inter-band shear."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_shear_study import PROTOCOL, ShearMeasurement, common


class BandContact:
    def speeds(self, n, gradient):
        center = (np.arange(n)+.5)/n
        return PROTOCOL['mean_speed_m_s']*(1+gradient*(2*center-1))

    def run(self, n, load, gradient):
        p = PROTOCOL
        h = p['width_m']/n
        k = p['total_n_m']/n
        d = np.diff(np.eye(n),axis=0)
        stiffness = k*(np.eye(n)+(p['shear_length_m']/h)**2*(d.T @ d))
        normal = np.full(n,load/n)
        limit = normal*p['static_coefficient']
        step = self.speeds(n,gradient)/RATE
        force = np.empty(p['frames'])
        extension = np.zeros(n)
        release = np.zeros(n,dtype=int)
        balance = float(abs(normal.sum()-load))
        for i in range(len(force)):
            # Maximal stick extension, projected onto each active traction cap.
            stick = extension + step
            extension = stick.copy()
            active = np.zeros(n,dtype=bool)
            for _ in range(n+1):
                traction = stiffness @ extension
                newly = (~active) & (traction>limit+1e-14)
                if not np.any(newly):
                    break
                active |= newly
                rhs = limit[active]-stiffness[np.ix_(active,~active)] @ stick[~active]
                extension[active] = np.linalg.solve(stiffness[np.ix_(active,active)],rhs)
            require(np.all(extension<=stick+1e-14) and np.all(traction>=-1e-14)
                    and np.all(traction<=limit+1e-13), 'Invalid unilateral slide')
            release[active & (release==0)] = i+1
            force[i] = traction.sum()
            balance = max(balance,float(abs(force[i]-k*extension.sum())))
        return force, release, balance


class ShearTrial:
    def __init__(self, measurement: ShearMeasurement, solver: BandContact):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence):
        before = self.measurement.baseline()
        require(json.loads(evidence)==before, 'Shear baseline mismatch')
        rows = []
        for old in before['cases']:
            load = old['support_n']
            target, frame = common(load)
            for gradient in PROTOCOL['gradients']:
                resolutions = []
                for n in PROTOCOL['bands']:
                    force, release, balance = self.solver.run(n,load,gradient)
                    require(np.all(release>0), 'Inconclusive. Missing band release')
                    left, right = int(release[0])-frame, int(release[-1])-frame
                    deviation = float(max(abs(force-target)))
                    if gradient:
                        valid = left*gradient>0 and right*gradient<0
                    else:
                        valid = deviation<=1e-8 and max(abs(left),abs(right))<=1
                    rms = float(np.sqrt(np.mean(force**2)))
                    resolutions.append(dict(bands=n, rms_n=rms, rms_change_n=rms-old['common_rms_n'],
                                            release_frames=release.tolist(), edge_lag_frames=[left,right],
                                            max_deviation_n=deviation, balance_n=balance,
                                            passed=valid and balance<=1e-8))
                change = abs(resolutions[-1]['rms_n']/resolutions[-2]['rms_n']-1)
                rows.append(dict(before=old, gradient=gradient, resolutions=resolutions, refinement=change,
                                 passed=change<.02 and all(row['passed'] for row in resolutions)))
        return dict(study=PROTOCOL['id'], baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    solver=type(self.solver).__qualname__, cases=rows,
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
