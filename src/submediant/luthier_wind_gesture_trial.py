"""MOVE23/24 and P43. Propagate independent finger, breath and pressure state."""
from hashlib import sha256
import json
from math import exp
from pathlib import Path

from .component_model import require
from .luthier_trombone_trial import TromboneSolver
from .luthier_vent_trial import VentSolver
from .luthier_wind_gesture_study import C, Pads, PROTOCOL, RATE, Slide, WindGestureMeasurement, pad_meter


def frames(length, block):
    for start in range(0,length,block):
        yield from range(start,min(start+block,length))


class WindGestureSolver:
    def __init__(self, vent: VentSolver, slide: TromboneSolver):
        self.vent, self.slide = vent, slide

    def pads(self, order, ms):
        def fraction(delayed):
            start = PROTOCOL['stagger_ms'] if delayed else 0.
            return min(1.,max(0.,(ms-start)/PROTOCOL['ramp_ms']))
        case = Pads(fraction(order=='close-first'),0.,0.,False,1-fraction(order=='open-first'))
        return pad_meter(case,self.vent.inlet(case))

    def brass(self, path, block):
        length = PROTOCOL['slide_length_m']
        launch = max(path.tongue_ms,path.breath_ms)/1000
        first = intended = arrival = None
        low = high = peak = 0.
        decay = exp(-1/(PROTOCOL['slide_ring_s']*RATE))
        for i in frames(round(.08*RATE),block):
            active = i/RATE>=launch
            upper = i/RATE<path.lip_ms/1000
            low = low*decay+(1-decay)*(active and not upper)
            high = high*decay+(1-decay)*(active and upper)
            peak = max(peak,high)
            if arrival is None and path.hand((i+1)/RATE)>=PROTOCOL['hand_m']:
                arrival, residual = i+1, high
            if first is None and max(low,high)>=PROTOCOL['gate_pa']:
                first = i+1
            if intended is None and low>=PROTOCOL['gate_pa']:
                intended = i+1
        require(None not in (arrival,first,intended), 'Inconclusive. Missing brass arrival')
        return dict(return_s=self.slide.arrival(path,launch,length), onset_frame=first,
                    intended_frame=intended, upper_lock=peak>=PROTOCOL['gate_pa'],
                    upper_at_arrival_pa=residual, arrival_frame=arrival,
                    destination_hz=C/(4*(length+2*path.hand(arrival/RATE))))

    def pipe(self, mode, gap_ms, block):
        # Persistent pressure envelopes. Advance the coupled ODE with RK4.
        gap = gap_ms*RATE//1000
        mouth = pressure = 1.
        for i in frames(gap+RATE//250,block):
            if i==gap:
                snapshot = dict(mouth_pa=mouth,internal_pa=pressure,
                                audible_pa=0. if mode=='mute' else pressure)
            supply = float(i>=gap or mode!='mouth')
            gate = float(i>=gap or mode!='tongue')

            def step(a,b):
                return ((supply-a)/(RATE*PROTOCOL['mouth_s']),
                        (gate*a-b)/(RATE*PROTOCOL['ring_s']))

            a,b = step(mouth,pressure)
            c,d = step(mouth+a/2,pressure+b/2)
            e,f = step(mouth+c/2,pressure+d/2)
            g,h = step(mouth+e,pressure+f)
            mouth += (a+2*c+2*e+g)/6
            pressure += (b+2*d+2*f+h)/6
        return dict(snapshot,after_4ms_pa=pressure)


def compare_row(row, observed, replay):
    def difference(values):
        return {key:values[key]-target for key,target in row['target'].items()}

    def valid(delta):
        tol = {'area_mm2':1e-9,'first_hz':.5,'return_s':1e-9}
        return all(abs(v)<=tol.get(k,1e-8 if k.endswith('_pa') else 0) for k,v in delta.items())
    old, new = difference(row['before']), difference(observed)
    return dict(row, after=observed, before_error=old, after_error=new, invariant=replay==observed,
                original_pass=valid(old), passed=valid(new) and replay==observed)


class WindGestureTrial:
    def __init__(self, measurement: WindGestureMeasurement, solver: WindGestureSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Wind gesture baseline mismatch')
        pads, slides, pipes = [], [], []
        for r in base['pads']:
            observed = self.solver.pads(r['order'],r['ms'])
            pads.append(compare_row(r,observed,self.solver.pads(r['order'],r['ms'])))
        for r in base['slides']:
            path = Slide(**r['gesture'])
            slides.append(compare_row(r,*(self.solver.brass(path,b) for b in (127,8192))))
        for r in base['pipes']:
            pipes.append(compare_row(r,*(self.solver.pipe(r['mode'],r['gap_ms'],b) for b in (127,8192))))

        def verdict(rows):
            return 'verified' if (all(r['passed'] for r in rows) and
                                  any(not r['original_pass'] for r in rows)) else 'refuted'
        verdicts = dict(MOVE23=verdict(pads),MOVE24=verdict(slides),
                        P43a=verdict([r for r in pipes if r['mode']=='tongue']),P43b=verdict(pipes))
        return dict(protocol=PROTOCOL, pads=pads, slides=slides, pipes=pipes, verdicts=verdicts,
                    implementation=type(self.solver).__qualname__,
                    verdict='verified' if set(verdicts.values())=={'verified'} else 'refuted',
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
