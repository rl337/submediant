"""MOVE05. Advance constrained tip velocity through the next contact."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import RATE, require
from .luthier_rebound_study import PROTOCOL, ReboundMeasurement, Stroke


class ReboundSolver:
    def solve(self, stroke: Stroke):
        drag = stroke.drag_per_s
        mass = PROTOCOL['mass_kg']
        e = PROTOCOL['restitution']
        dt = 1/RATE
        v = e*stroke.incoming_m_s
        first = mass*(stroke.incoming_m_s+v)
        height = peak = grip = 0.
        for frame in range(RATE):
            # Implicit midpoint with fixed maximum downward drive.
            dv = -dt*(PROTOCOL['max_down_m_s2']+drag*v)/(1+dt*drag/2)
            next_height = height + dt*(v+dv/2)
            if v>0:
                fraction = min(1.,-v/dv)
                rise = dt*fraction*(v+fraction*dv/2)
                peak = height + rise
                grip += dt*fraction*mass*drag*(v+fraction*dv/2)
            if next_height<=0:
                fraction = height/(height-next_height)
                return dict(height_m=peak,first_ns=first,second_ns=-mass*(1+e)*(v+fraction*dv),
                            time_s=(frame+fraction)*dt,grip_to_apex_ns=grip)
            height = next_height
            v += dv
        raise ValueError('Inconclusive. Unresolved tip return')


class ReboundTrial:
    def __init__(self, measurement: ReboundMeasurement, solver: ReboundSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Rebound evidence mismatch')
        cases = []
        for row in base['cases']:
            stroke = Stroke(**row['stroke'])
            result = self.solver.solve(stroke)
            delta = {k:result[k]-v for k,v in row['free'].items()}
            errors = {k:result[k]-v for k,v in row['target'].items()}
            passed = all(abs(v) <= (1/RATE if k=='time_s' else 1e-6) for k,v in errors.items())
            if stroke.drag_per_s:
                free = cases[-1]['result']
                passed = (passed and all(result[k]<free[k] for k in ('time_s','height_m','second_ns'))
                          and free['first_ns']==result['first_ns']
                          and abs(errors['time_s'])<abs(row['target']['time_s']-row['free']['time_s']))
            cases.append(dict(before=row,result=result,delta=delta,errors=errors,passed=passed))
        return dict(protocol=PROTOCOL, cases=cases, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.solver).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(row['passed'] for row in cases) else 'refuted')
