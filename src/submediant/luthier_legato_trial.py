"""MOVE16 and XS05. Endpoint finger work, point damping and geometric extension."""
from hashlib import sha256
import json
from math import log2, pi, sqrt
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .guitar_candidate import TUNING
from .guitar_scale import StringCourse
from .luthier_legato_study import Gesture, LegatoMeasurement, PROTOCOL, length, modes
from .luthier_slide_trial import SlideLoss


class LegatoSolver:
    def __init__(self, loss: SlideLoss):
        self.loss = loss

    def energy(self, course: StringCourse, g: Gesture):
        p = PROTOCOL
        mass, omega = modes(course,g.end)
        k = np.arange(1,p['modes']+1)*pi
        q = np.zeros_like(k)
        v = np.zeros_like(k)
        v[0] = sqrt(2*p['initial_j']/mass)
        corner = p['position']
        if g.kind=='hammer':
            v += p['impact_ns']*np.sin(k*corner)/mass
        elif g.kind=='pull':
            q += 2*p['release_m']*np.sin(k*corner)/(k*k*corner*(1-corner))
        shape = np.sin(k*(g.mute_fraction or 0.))
        # A single damper samples the total local velocity and distributes a signed force.
        def acceleration(x, speed):
            return -omega**2*x - (p['drag_ns_m']/mass)*(shape@speed)*shape

        def stored():
            return float(.5*mass*(v@v+(omega*q)@(omega*q)))

        initial = stored()
        h = 1/RATE
        for _ in range(p['frames']):
            a = acceleration(q,v)
            vb = v+h*a/2
            b = acceleration(q+h*v/2,vb)
            vc = v+h*b/2
            c = acceleration(q+h*vb/2,vc)
            vd = v+h*c
            d = acceleration(q+h*vc,vd)
            q += h*(v+2*vb+2*vc+vd)/6
            v += h*(a+2*b+2*c+d)/6
        return initial, stored()

    def observe(self, course: StringCourse, g: Gesture, segments):
        launch, remaining = self.energy(course,g)
        travel = 0.
        crossings = []
        if g.kind=='slide':
            crossings = self.loss.trace(segments,127)[0]
            travel = sum(abs(length(course,s['right'])-length(course,s['left'])) for s in segments)
        return dict(launch_j=launch, remaining_j=remaining, travel_m=travel,
                    crossings=crossings, landed=int(g.kind=='hammer'), lifted=int(g.kind=='pull'),
                    finger_attacks=int(launch>PROTOCOL['initial_j']+1e-12), new_picks=0)

    def excursion(self, course: StringCourse, fret, amplitude):
        wave_number = pi/length(course,TUNING[0]+fret)
        tension = course.tension_n(440*2**((TUNING[0]-69)/12))
        effective = tension + course.rigidity_nm2*wave_number**2
        strain = (wave_number*amplitude)**2/4
        extra = strain*course.young_pa*pi*course.core_diameter_m**2/4
        return 600*log2(1+extra/effective)


def score(row, target):
    events = ('crossings','landed','lifted','finger_attacks','new_picks')
    return dict(energy_j=max(abs(row[k]-target[k]) for k in ('launch_j','remaining_j')),
                travel_m=abs(row['travel_m']-target['travel_m']),
                event_errors=sum(row[k]!=target[k] for k in events))


class LegatoTrial:
    def __init__(self, measurement: LegatoMeasurement, solver: LegatoSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        baseline = self.measurement.baseline()
        require(json.loads(raw)==baseline,'MOVE16 baseline mismatch')
        course = self.measurement.course
        gestures = []
        for r in baseline['gestures']:
            after = self.solver.observe(course, Gesture(**r['gesture']), r['segments'])
            old = score(r['before'],r['target'])
            new = score(after,r['target'])
            passed = new['energy_j']<=1e-9 and new['travel_m']<=1e-10 and not new['event_errors']
            gestures.append(dict(r,after=after,errors=new,delta={k:new[k]-old[k] for k in old},
                                 passed=passed))
        mute = []
        for i in range(0,len(gestures),3):
            free, near, far = [g['after']['remaining_j'] for g in gestures[i:i+3]]
            mute.append(max(near,far)<free and abs(near-far)>1e-7)
        motion = (all(mute) and all(g['passed'] for g in gestures) and
                  all(sum(g['delta'][k] for g in gestures)<0 for k in ('energy_j','event_errors')))
        stretch = []
        for r in baseline['stretch']:
            actual = self.solver.excursion(course,r['fret'],r['amplitude_m'])
            error = abs(actual-r['target_cents'])
            stretch.append(dict(r,after_cents=actual,error_cents=error,
                                delta_cents=error-abs(r['fixed_cents']-r['target_cents'])))
        ratios = [b['after_cents']/a['after_cents'] if a['after_cents']>0 else None
                  for a,b in zip(stretch[::2],stretch[1::2],strict=True)]
        dynamic = (all(r is not None and abs(r-4)<=.01 for r in ratios)
                   and all(r['after_cents']>0 and r['error_cents']<=1e-5 for r in stretch)
                   and sum(r['delta_cents'] for r in stretch)<0)
        verdicts = {key:'verified' if ok else 'refuted' for key,ok in [('MOVE16',motion),('XS05',dynamic)]}
        return dict(baseline,gestures=gestures,stretch=stretch,mute_checks=mute,ratios=ratios,
                    implementation=type(self.solver).__qualname__,verdicts=verdicts,
                    verdict='verified' if motion and dynamic else 'refuted',
                    baseline_sha256=sha256(raw).hexdigest(),trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
