"""MOVE04/06/07. Resolve 3D clearance, rim coincidence and commanded tip flights."""
from hashlib import sha256
import json
from math import atan2, dist, isclose
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_head_study import HeadStrike
from .luthier_head_trial import HeadProjection
from .luthier_rebound_study import Stroke
from .luthier_rebound_trial import ReboundSolver
from .luthier_stroke_study import PROTOCOL, StrokeMeasurement, Tap, summarize


class StickMotion:
    def __init__(self, head: HeadProjection, bounce: ReboundSolver):
        self.head, self.bounce = head, bounce

    def posture(self, crossed, height_m):
        # Two horizontal, equal-length sticks. In plan view the nearest points
        # are fixed throughout these vertical strokes.
        tips = np.array([[-.09,.30],[.09,.30]])
        hands = np.array([[.09,.06],[-.09,.06]]) if crossed else tips-[0.,.30]
        shafts = tips-hands
        fractions = np.linalg.lstsq(np.column_stack((shafts[0],-shafts[1])),
                                    hands[1]-hands[0],rcond=None)[0].clip(0,1)
        points = hands+shafts*fractions[:,None]
        t = np.linspace(0.,1.,PROTOCOL['approach_frames']+1)
        hat, snare = .080+t*(height_m-.080), .040*(1-t)
        spacing = float(np.hypot(dist(*points),hat-snare).min())
        clearance = spacing-2*PROTOCOL['shaft_radius_m']
        return dict(clearance_m=clearance, collision=clearance < -1e-12,
                    hat_travel_m=float(abs(np.diff(hat)).sum()),
                    snare_travel_m=float(abs(np.diff(snare)).sum()),
                    torso_rad=.5*atan2(*shafts[0]))

    def geometry(self, hit, slope, separate):
        reach = PROTOCOL['head_radius_m']*(1-hit.radius)
        height = slope*reach-PROTOCOL['rim_height_m']
        delay = round(height*RATE/PROTOCOL['normal_speed_m_s'])
        return dict(signed=self.head.project(hit).tolist(), rim_frame=0 if separate else delay,
                    sticks=2 if separate else 1)

    def burst(self, commands, block):
        events = []
        states = [(0.,c.speed_m_s) for c in commands]
        for begin in range(0,max(c.frame+c.drive_frames for c in commands),block):
            for i,c in enumerate(commands):
                elapsed,speed = states[i]
                while round(elapsed)<c.drive_frames and c.frame+round(elapsed)<begin+block:
                    flight = self.bounce.solve(Stroke(speed,0.))
                    events.append((c.frame+round(elapsed),i,flight['first_ns']))
                    step = flight['time_s']*RATE
                    require(step>1, 'Inconclusive. Unresolved rebound')
                    elapsed += step
                    speed *= flight['second_ns']/flight['first_ns']
                states[i] = elapsed,speed
        return summarize(events)


def same_hit(a,b):
    return (a['sticks']==b['sticks'] and a['rim_frame']==b['rim_frame']
            and np.max(np.abs(np.subtract(a['signed'],b['signed'])))<=1e-8)


def same_roll(a,b):
    return (all(a[k]==b[k] for k in ('frames','sources','gaps','overlaps'))
            and np.allclose(a['impulses_ns'],b['impulses_ns'],atol=1e-6,rtol=0))


class StrokeTrial:
    def __init__(self, measurement: StrokeMeasurement, motion: StickMotion):
        self.measurement, self.motion = measurement, motion

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'Stroke baseline mismatch')
        for row in before['postures']:
            target = row['target']
            current = self.motion.posture(row['crossed'],row['height_m'])
            row.update(after=current, previous_error=row['projected_collision']!=target['collision'],
                       passed=all(isclose(current[k],v,abs_tol=1e-9,rel_tol=0) for k,v in target.items()))
        for row in before['hits']:
            current = self.motion.geometry(HeadStrike(**row['hit']),row['slope'],row['separate'])
            row.update(after=current, previous_error=not same_hit(row['before'],row['target']),
                       passed=bool(same_hit(current,row['target'])))
        for row in before['bursts']:
            commands = tuple(Tap(**c) for c in row['commands'])
            a,b = [self.motion.burst(commands,n) for n in (127,512)]
            row.update(after=a, previous_error=not same_roll(row['before'],row['target']),
                       passed=bool(a==b and same_roll(a,row['target'])))
        scores = {}
        verdicts = {}
        for key,field in [('MOVE04','postures'),('MOVE06','hits'),('MOVE07','bursts')]:
            prior = sum(r['previous_error'] for r in before[field])
            current = sum(not r['passed'] for r in before[field])
            scores[key] = dict(before=prior,after=current,delta=current-prior)
            verdicts[key] = 'verified' if current==0 and prior>0 else 'refuted'
        return dict(before, scores=scores, verdicts=verdicts,
                    implementation=type(self.motion).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    baseline_sha256=sha256(raw).hexdigest(),
                    verdict='verified' if all(v=='verified' for v in verdicts.values()) else 'refuted')
