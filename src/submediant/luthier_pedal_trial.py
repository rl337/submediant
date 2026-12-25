"""MOVE10. Frame-stepped foot motion and pressure-sensitive energy decay."""
from hashlib import sha256
import json
from math import exp
from pathlib import Path

from .component_model import require
from .luthier_pedal_study import Closure, PedalMeasurement, PROTOCOL, ramp


class PedalMotion:
    def run(self, c: Closure, rate):
        gap = PROTOCOL['gap_m']
        step = c.speed_m_s / rate
        frames = 0
        while gap > 1e-12:
            gap = max(0., gap-step)
            frames += 1
        mass = PROTOCOL['mass_kg']
        impulse = 0. if c.silent else mass*c.speed_m_s
        total = impulse**2/(2*mass)
        wash = total*(.25+.5*c.speed_m_s)
        ping = total-wash
        grip = max(0., (c.grip-PROTOCOL['dead_zone'])/(1-PROTOCOL['dead_zone']))
        factors = [tuple(exp(-(base+load*extra)/rate) for base, extra in
                         zip(PROTOCOL['hold_rates_s'], PROTOCOL['added_rates_s'], strict=True))
                   for load in (0., grip)]
        e90 = None
        for i in range(rate):
            held = i < rate*c.hold_ms//1000
            if not held:
                gap = min(PROTOCOL['gap_m'], gap+step)
            a, b = factors[held]
            wash *= a
            ping *= b
            if total and e90 is None and wash+ping <= .1*total:
                e90 = 1000*(i+1)/rate
            if i+1 == rate*60//1000:
                observed = dict(wash_j=wash, ping_j=ping, residual_j=wash+ping, gap_at_60_m=gap)
            if i+1 >= rate*60//1000 and (e90 is not None or not total):
                break
        return dict(**observed, impulse_ns=impulse, contact_ms=1000*frames/rate, e90_ms=e90)

    def switches(self, rate):
        alpha = 1-exp(-1000/(rate*PROTOCOL['smoothing_ms']))
        low, high = PROTOCOL['thresholds']
        filtered = 0.
        closed = False
        times = []
        for i, value in enumerate(ramp(rate)):
            filtered += alpha*(value-filtered)
            if (closed and filtered <= low) or (not closed and filtered >= high):
                closed = not closed
                times.append(1000*i/rate)
        return times


class PedalTrial:
    def __init__(self, measurement: PedalMeasurement, motion: PedalMotion):
        self.measurement = measurement
        self.motion = motion

    def compare(self, raw):
        before = json.loads(raw)
        require(before == self.measurement.baseline(), 'MOVE10 baseline mismatch')
        cases, ramps = [], []
        for control in before['ramps']:
            rate = control['rate']
            times = self.motion.switches(rate)
            ramps.append(dict(**control, transition_ms=times,
                              passed=len(times) == 2 and times[0] < 200 < times[1]
                              and control['switches'] > 2))
            for row in before['cases']:
                c = Closure(**row['motion'])
                observed = self.motion.run(c, rate)
                target = dict(**row['target'], contact_ms=row['contact_ms'],
                              gap_at_60_m=row['gap_at_60_m'])
                delta = {k: observed[k]-v for k, v in target.items()
                         if v is not None and observed[k] is not None}
                passed = (all((v is None) == (observed[k] is None) for k, v in target.items())
                          and all(abs(d) <= (PROTOCOL['max_time_error_ms'] if k.endswith('_ms')
                                  else PROTOCOL['max_absolute_error']) for k, d in delta.items()))
                cases.append(dict(rate=rate, motion=row['motion'], observed=observed, delta=delta,
                                  gain_only_delta_j=observed['residual_j']-row['gain_only']['residual_j'],
                                  passed=passed))
        fast = [r['observed']['residual_j'] for r in cases if r['motion']['grip'] == 1
                and not r['motion']['silent'] and r['motion']['hold_ms'] == 5]
        slow = [r['observed']['residual_j'] for r in cases if r['motion']['grip'] == 1
                and not r['motion']['silent'] and r['motion']['hold_ms'] == 60]
        passed = (all(r['passed'] for r in cases+ramps)
                  and all(x > y for x, y in zip(fast, slow, strict=True))
                  and all(abs(x-y) <= .1 for x, y in zip(*(r['transition_ms'] for r in ramps), strict=True)))
        return dict(cases=cases, ramps=ramps, protocol=PROTOCOL, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.motion).__qualname__,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if passed else 'refuted')
