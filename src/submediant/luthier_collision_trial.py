"""Unilateral contact and approach losses on a bass partial."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import RATE, require
from .luthier_collision_study import BoardRelease, CollisionMeasurement, MODE, PROTOCOL


class BoardContact:
    def force(self, release: BoardRelease, t, x, v):
        penetration = max(0., x-release.gap(t))
        approach = max(0., v-release.retreat_m_s)
        return PROTOCOL['stiffness_n_m15']*penetration**1.5*(1+PROTOCOL['approach_s_m']*approach)

    def run(self, release: BoardRelease, subdivisions):
        h = 1/(RATE*subdivisions)
        omega2 = MODE.stiffness/MODE.mass_kg
        first = None
        impulse = minimum = peak = 0.
        x, v = -release.amplitude_m, 0.

        def acceleration(t, x, v):
            return -omega2*x - 2*MODE.gamma_s*v - self.force(release,t,x,v)/MODE.mass_kg

        for i in range(PROTOCOL['duration_frames']*subdivisions):
            t = i*h
            f = self.force(release,t,x,v)
            peak, minimum = max(peak,f), min(minimum,f)
            impulse += f*h
            if f > 0 and first is None:
                first = t
            a = acceleration(t,x,v)
            vb = v+h*a/2
            b = acceleration(t+h/2,x+h*v/2,vb)
            vc = v+h*b/2
            c = acceleration(t+h/2,x+h*vb/2,vc)
            vd = v+h*c
            d = acceleration(t+h,x+h*vc,vd)
            x += h*(v+2*vb+2*vc+vd)/6
            v += h*(a+2*b+2*c+d)/6
        require(x <= release.gap(t+h), 'Inconclusive. Contact remains at measurement end')
        return dict(first_s=first, min_n=minimum, peak_n=peak, impulse_ns=impulse,
                    x_m=x, energy_j=MODE.energy(x,v))


class CollisionTrial:
    def __init__(self, measurement: CollisionMeasurement, solver: BoardContact):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence):
        before = self.measurement.baseline()
        require(json.loads(evidence) == before, 'Collision baseline mismatch')
        rows = []
        for old in before['cases']:
            release = BoardRelease(**old['release'])
            coarse, fine = [self.solver.run(release,n) for n in PROTOCOL['subdivisions']]
            change = abs(fine['energy_j']-coarse['energy_j'])/old['initial_j']
            require(change < 1e-5, 'Inconclusive. Energy refinement')
            delta = (fine['energy_j']-old['free_energy_j'])/old['initial_j']
            timing = None
            if old['crossing_s'] is None:
                passed = (fine['first_s'] is None and abs(delta) < 1e-8 and
                          abs(fine['x_m']-old['free_x_m']) < 1e-8*release.amplitude_m)
            else:
                if fine['first_s'] is not None:
                    timing = (fine['first_s']-old['crossing_s'])*RATE
                passed = timing is not None and abs(timing)<=1 and fine['impulse_ns']>0 and delta<0
            rows.append(dict(before=old, after=fine, timing_frames=timing, energy_change_fraction=delta,
                             refinement=change, passed=passed and fine['min_n'] >= 0))
        return dict(study=PROTOCOL['id'], cases=rows, baseline_sha256=sha256(evidence).hexdigest(),
                    solver=type(self.solver).__qualname__, trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
