"""HIT07. Centered differences with a unilateral point contact."""
from hashlib import sha256
import json
import math

import numpy as np

from .component_model import require
from .luthier_snare_study import PROTOCOL, SnareMeasurement, WireCase, measure


class SnareSolver:
    def solve(self, c: WireCase):
        dt = 1/PROTOCOL['rate']
        n = round(PROTOCOL['duration_s']/dt)
        t,h,w = np.zeros((3,n+2))
        d = dt*c.loss_s/2
        # Taylor step back from zero displacement and an initial velocity.
        (t if c.source=='tom' else h)[0] = -(1+d)*dt*c.speed_m_s
        mt,mh,mw = [dt**2/m for m in (c.tom_kg,c.head_kg,c.wire_kg)]
        at,ah,aw = [2-(math.tau*dt*f)**2 for f in (c.tom_hz,c.head_hz,c.wire_hz)]
        for i in range(1,n+1):
            link = c.link_n_m*(t[i]-h[i])
            wire = c.contact_n_m*max(0.,h[i]-w[i]-c.gap_m)
            t[i+1] = (at*t[i]-(1-d)*t[i-1]-mt*link)/(1+d)
            h[i+1] = (ah*h[i]-(1-d)*h[i-1]+mh*(link-wire))/(1+d)
            w[i+1] = (aw*w[i]-(1-d)*w[i-1]+mw*wire)/(1+d)
        return measure(c,h[1:-1],w[1:-1],(w[2:]-w[:-2])/(2*dt))


class SnareTrial:
    def __init__(self, measurement: SnareMeasurement, solver: SnareSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw) == base, 'HIT07 evidence mismatch')
        rows = []
        for row in base['cases']:
            actual = self.solver.solve(WireCase(**row['case']))
            target = row['target']
            delta = actual['duty']-target['duty']
            timing = None
            if target['onset_s'] is None:
                passed = actual == target
            elif actual['onset_s'] is None:
                passed = False
            else:
                timing = actual['onset_s']-target['onset_s']
                passed = (abs(timing)<=PROTOCOL['max_error_s'] and abs(delta)<=PROTOCOL['max_duty_error']
                          and actual['absolute_work_j']>0)
            rows.append(dict(before=row, actual=actual, onset_error_s=timing, duty_error=delta,
                             duty_change=actual['duty']-row['isolated']['duty'], passed=passed))
        return dict(study=PROTOCOL['id'], solver=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(), cases=rows,
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
