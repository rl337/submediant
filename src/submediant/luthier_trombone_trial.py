"""WIND03. Advance a trapped pulse and track both ends of a slide packet."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path

from .component_model import require
from .luthier_trombone_study import (
    C, PROTOCOL, RATE, TromboneMeasurement, Travel, ValveGesture, powers,
)
from .luthier_valve_study import ValveBore
from .luthier_valve_trial import ValveSolver


@dataclass(frozen=True)
class HeldSlide:
    extension_m: float

    def hand(self, t):
        return self.extension_m


class TromboneSolver:
    implementation_id = 'rigid-loop-moving-elbow-v1'

    def __init__(self, junctions: ValveSolver):
        self.junctions = junctions

    def branch(self, bore: ValveBore, gesture: ValveGesture, loss):
        leg = round(bore.slide_m*RATE/C)
        gain = math.exp(-loss/RATE)
        wave = float(self.junctions.junction(gesture.opening(0))[2,0])
        toward_tail = True
        stored = lost = 0.
        for frame in range(1, gesture.reopen_frame+leg+1):
            lost += wave**2*(1-gain**2)/RATE
            wave *= gain
            if frame == gesture.reopen_frame:
                stored = wave**2/RATE
            if frame % leg:
                continue
            if gesture.opening(frame):
                outgoing = wave*float(self.junctions.junction(gesture.opening(frame))[0,2])
                return dict(frame=frame, exit='tail' if toward_tail else 'lead',
                            stored_j=stored, returned_j=outgoing**2/RATE, lost_j=lost,
                            pressure_pa=outgoing*math.sqrt(bore.endpoint(bore.slide_m).impedance))
            # A rigid seal reflects pressure with positive sign.
            toward_tail = not toward_tail
        raise ValueError('Inconclusive. No reopened port')

    def scatter(self, pressures, impedances):
        z1, z2 = impedances
        a,b = [x/math.sqrt(z) for x,z in zip(pressures,impedances,strict=True)]
        r = (z2-z1)/(z1+z2)
        t = 2*math.sqrt(z1*z2)/(z1+z2)
        return [(r*a+t*b)*math.sqrt(z1), (t*a-r*b)*math.sqrt(z2)]

    def arrival(self, path: Travel | HeldSlide, launch, length):
        # Interpolate the acoustic front's first crossing of the moving elbow.
        def gap(t):
            return length/2+path.hand(t)-C*(t-launch)

        t = launch
        for i in range(1, RATE):
            next_t = launch+i/RATE
            if gap(next_t) <= 0:
                hit = t+(next_t-t)*gap(t)/(gap(t)-gap(next_t))
                return hit+(length/2+path.hand(hit))/C
            t = next_t
        raise ValueError('Inconclusive. No slide return')

    def motion(self, path, length):
        duration = PROTOCOL['packet_s']
        launch = path.launch_s
        first = self.arrival(path, launch, length)
        last = self.arrival(path, launch+duration, length)
        require(last>first, 'Inconclusive. Reversed packet')
        ratio = duration/(last-first)
        hit = (launch+first)/2
        velocity = RATE*(path.hand(hit+.5/RATE)-path.hand(hit-.5/RATE))
        # Force on the elbow follows the incoming plus reflected momentum flux.
        work = -velocity*duration*(1+ratio)/C
        return dict(time_s=first-launch, ratio=ratio, work_j=work,
                    residual_j=duration*(ratio-1)-work)


class TromboneTrial:
    def __init__(self, measurement: TromboneMeasurement, solver: TromboneSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        data = json.loads(raw)
        require(data==self.measurement.baseline(), 'WIND03 baseline mismatch')
        p = PROTOCOL
        for row in data['loops']:
            result = self.solver.branch(ValveBore(**row['bore']), ValveGesture(**row['gesture']),
                                        row['loss_per_s'])
            expected = row['target']
            delta = {k:result[k]-row['before'][k] for k in row['before']}
            residual = result['returned_j']+result['lost_j']-1/RATE
            passed = (result['frame']==expected['frame'] and result['exit']==expected['exit']
                      and abs(result['pressure_pa']/expected['pressure_pa']-1)<=p['max_ratio_error']
                      and abs(residual)<=p['max_energy_j']
                      and all(abs(result[k]-expected[k])<=p['max_energy_j'] for k in delta)
                      and abs(result['returned_j']-expected['returned_j'])<expected['returned_j'])
            row.update(after=result, delta_j=delta, residual_j=residual, passed=passed)
        loop = all(r['passed'] for r in data['loops'])

        for row in data['ports']:
            a,z = row['incident_pa'], row['impedances']
            output = powers(a,self.solver.scatter(a,z),z)
            def error(values):
                return max(abs(x-y) for x,y in zip(values,row['target_w'],strict=True))
            row.update(after_w=output, reduction_w=error(row['before_w'])-error(output),
                       passed=max(error(output),abs(sum(output)))<=p['max_power_w'])
        ports = (all(r['passed'] for r in data['ports']) and
                 sum(r['reduction_w'] for r in data['ports'])>0)

        for row in data['motion']:
            result = self.solver.motion(Travel(**row['path']), row['length_m'])
            target = row['target']
            delta = {k:abs(row['before'][k]-v)-abs(result[k]-v) for k,v in target.items()}
            passed = (abs(result['time_s']-target['time_s'])<=p['max_time_s']
                      and abs(result['ratio']-target['ratio'])<=p['max_ratio_error']
                      and abs(result['work_j']-target['work_j'])<=p['max_energy_j']
                      and abs(result['residual_j'])<=p['max_energy_j'])
            row.update(after=result, reduction=delta, passed=passed)

        fixed = HeldSlide(0.)
        extended = HeldSlide(p['hand_travel_m'])
        length = data['motion'][0]['length_m']
        extra = C*(self.solver.arrival(extended,0.,length)-
                   self.solver.arrival(fixed,0.,length))
        slide = (all(r['passed'] for r in data['motion']) and abs(extra-.020)<=C*p['max_time_s']
                 and all(sum(r['reduction'][k] for r in data['motion'])>0
                         for k in ('time_s','work_j','ratio')))
        verdicts = {key:'verified' if ok else 'refuted' for key,ok in
                    (('P13a',loop), ('P54b',loop and slide), ('XA08',ports), ('WIND03',loop and slide))}
        return dict(**data, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    candidate=self.solver.implementation_id, extra_path_m=extra,
                    verdicts=verdicts, verdict='verified' if loop and ports and slide else 'refuted')
