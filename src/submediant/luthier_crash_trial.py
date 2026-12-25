"""HIT09. Integrate a symmetric two-coordinate quartic potential."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_crash_study import CrashMeasurement, PlateReduction, PROTOCOL, reduction


class CrashSolver:
    def solve(self, plate: PlateReduction, speed):
        a,b,c,d,e = plate.potential
        k,l = (float(w*w) for w in plate.omega)
        p,q = map(float, plate.damping)
        rate = PROTOCOL['candidate_hz']
        dt = 1/rate

        def slope(x,y,u,v):
            return (u, v, -p*u-k*x-4*a*x**3-3*b*x*x*y-2*c*x*y*y-d*y**3,
                    -q*v-l*y-b*x**3-2*c*x*x*y-3*d*x*y*y-4*e*y**3)

        state = (0.,0.,speed,0.)
        upper = []
        total = [1.]
        for _ in range(rate*PROTOCOL['duration_ms']//1000):
            def advance(change, step):
                return tuple(x+step*dx for x,dx in zip(state,change,strict=True))
            first = slope(*state)
            second = slope(*advance(first,dt/2))
            third = slope(*advance(second,dt/2))
            fourth = slope(*advance(third,dt))
            x,y,u,v = state
            upper.append((l*y*y+v*v)/speed**2)
            state = advance([(j+2*m+2*n+r)/6 for j,m,n,r in
                             zip(first,second,third,fourth,strict=True)],dt)
            x,y,u,v = state
            strain = a*x**4+b*x**3*y+c*x*x*y*y+d*x*y**3+e*y**4
            total.append((k*x*x+l*y*y+u*u+v*v+2*strain)/speed**2)
        curve = np.reshape(upper,(-1,rate*PROTOCOL['bin_ms']//1000)).mean(axis=1)
        return curve, float(np.max(np.diff(total)))


class CrashTrial:
    def __init__(self, measurement: CrashMeasurement, solver: CrashSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw) == base, 'HIT09 evidence mismatch')
        rows = []
        for row in base['cases']:
            curve, gain = self.solver.solve(reduction(), row['speed'])
            require(curve.shape == (30,) and np.isfinite(curve).all() and np.isfinite(gain),
                    'Invalid transfer trajectory')
            error = float(np.sqrt(np.mean((curve-row['target'])**2)))
            offset = int(curve.argmax()-np.argmax(row['target']))
            passed = (error <= row['rms_error']*PROTOCOL['max_error_ratio']
                      and abs(offset) <= PROTOCOL['max_peak_bins']
                      and gain <= PROTOCOL['max_relative_step_gain'])
            rows.append(dict(before=row, rms_error=error, rms_change=error-row['rms_error'],
                             peak_bin_delta=offset, max_step_gain=gain, passed=passed,
                             curve=curve.tolist()))
        return dict(study=PROTOCOL['id'], solver=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(), cases=rows,
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
