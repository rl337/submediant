"""MOVE09. Advance one head mode at fixed rate under a unilateral pad."""
from hashlib import sha256
import json
from math import tau
from pathlib import Path

from .component_model import RATE, require
from .luthier_kick_study import Kick, KickMeasurement, PROTOCOL


class KickSolver:
    def solve(self, kick: Kick, rate):
        p = PROTOCOL
        dt = 1/rate
        omega2 = (tau*p['head_hz'])**2

        def tip(t):
            return p['ratio']*kick.board_m(t)

        def acceleration(t, x, v):
            load = p['pad_n_m']*max(0., tip(t)-x)
            return load/p['head_mass_kg']-omega2*x-2*p['damping_per_s']*v

        x = v = 0.
        contact = returned = residual = None
        speed = (4*tip(dt)-tip(2*dt))/(2*dt)
        for frame in range(rate//10):
            t = frame*dt
            if frame == rate*p['residual_ms']//1000:
                residual = dict(velocity_m_s=v, energy_j=.5*p['head_mass_kg']*(v*v+omega2*x*x))
            if returned is None and tip(t) <= p['rest_m']+1e-12:
                returned = t
            if frame and contact is None and tip(t) <= x:
                contact = t
            if contact is not None and tip(t) > x:
                require(returned is not None and residual is not None,
                        'Inconclusive. Premature recontact')
                return dict(contact_s=contact, return_s=returned, second_s=t,
                            speed_m_s=speed, **residual)
            # RK4 with the contact branch evaluated independently at each stage.
            a = acceleration(t, x, v)
            vb = v+dt*a/2
            b = acceleration(t+dt/2, x+dt*v/2, vb)
            vc = v+dt*b/2
            c = acceleration(t+dt/2, x+dt*vb/2, vc)
            vd = v+dt*c
            d = acceleration(t+dt, x+dt*vc, vd)
            x += dt*(v+2*vb+2*vc+vd)/6
            v += dt*(a+2*b+2*c+d)/6
        raise ValueError('Inconclusive. No second kick')


class KickTrial:
    def __init__(self, measurement: KickMeasurement, solver: KickSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        before = json.loads(raw)
        require(before==self.measurement.baseline(), 'Kick evidence mismatch')
        groups = []
        p = PROTOCOL
        for rate in (RATE, 2*RATE):
            rows = []
            for row in before['cases']:
                result = self.solver.solve(Kick(**row['inputs']), rate)
                delta = {k:result[k]-v for k,v in row['fixed'].items()}
                error = {k:result[k]-v for k,v in row['target'].items()}
                passed = (all(abs(error[k]) <= p['max_frames']/rate
                              for k in ('return_s','contact_s','second_s')) and
                          abs(error['velocity_m_s']) <= p['max_motion_error_m_s'] and
                          abs(error['energy_j']) <= p['max_energy_error_j'] and
                          abs(error['speed_m_s']) <= 1e-10)
                rows.append(dict(before=row, after=result, delta=delta, error=error, passed=passed))
            down, held_down, up, held_up = [r['after'] for r in rows]
            heel = all(a[k] < b[k] for a,b in ((up,down),(held_up,held_down))
                       for k in ('return_s','second_s'))
            burial = all(a[k] > b[k] for a,b in ((held_down,down),(held_up,up))
                         for k in ('contact_s','second_s','energy_j'))
            previous = sum(abs(r['fixed']['second_s']-r['target']['second_s']) for r in before['cases'])
            current = sum(abs(r['error']['second_s']) for r in rows)
            groups.append(dict(rate_hz=rate, cases=rows, heel=heel, burial=burial,
                               previous_s=previous, current_s=current,
                               passed=heel and burial and current<previous and all(r['passed'] for r in rows)))
        return dict(study=p['id'], groups=groups, implementation=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(g['passed'] for g in groups) else 'refuted')
