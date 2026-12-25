"""MOVE17–19. Carry the physical bow position and the unforced string state."""
import cmath
from hashlib import sha256
import json
import math
from pathlib import Path

from .component_model import RATE, require
from .luthier_bow_travel_study import BowTravelMeasurement, PROTOCOL
from .luthier_equipment import RibbonLoad


class BowMotion:
    def __init__(self, ribbon: RibbonLoad):
        self.ribbon = ribbon

    def travel(self, native, start, block):
        # Integer mm times sample rate retains exact endpoints at block boundaries.
        pos = start*RATE
        exhausted = previous = None
        turns = 0
        stop = native['second_start']+PROTOCOL['gate_frames']
        for lo in range(0,stop,block):
            for frame in range(lo,min(stop, lo+block)):
                direction = native['directions'][int(frame>=native['second_start'])]
                turns += previous is not None and direction!=previous
                previous = direction
                pos += PROTOCOL['speed_mm_s']*(1 if direction=='down' else -1)
                if exhausted is None and not 0 <= pos <= RATE*PROTOCOL['hair_mm']:
                    exhausted = frame+1
        return dict(end_mm=pos/RATE, turns=turns, first_overrun=exhausted)

    def hands(self, row, block):
        native = row['native']
        a,b = (int(s.split('-')[-1]) for s in native['strings'])
        angle = abs(a-b)*PROTOCOL['angle_per_string_rad']
        lead = native['second_start']-row['second_landing']
        chord = native['second_start']==0
        require(native['shared'] and chord != native['crossing'], 'Incompatible bow gesture')
        conflicts = []
        if chord and len(set(row['fingers']))<2:
            conflicts.append('finger')
        if not chord and angle*RATE > PROTOCOL['max_rate_rad_s']*native['handoff_frames']:
            conflicts.append('angle')
        if lead < PROTOCOL['minimum_lead_frames']:
            conflicts.append('landing')
        n = 2 if chord else 1
        forces = self.ribbon.distribute(PROTOCOL['normal_n'], [0.]*n, [PROTOCOL['support_n_m']]*n)
        return dict(conflicts=conflicts, angle_rad=angle, lead_frames=lead, loads_n=forces.tolist(),
                    travel_mm=self.travel(native,0,block)['end_mm'])

    def advance(self, phase, frames, block):
        state = (1, 1j, -1, -1j)[phase]
        step = cmath.exp(complex(-PROTOCOL['decay_per_s'],math.tau*PROTOCOL['mode_hz'])/RATE)
        for lo in range(0,frames,block):
            for _ in range(lo,min(frames,lo+block)):
                state *= step
        return [state.real,state.imag]

    def lift(self, row, block):
        g = PROTOCOL['gravity_m_s2']
        velocity = math.sqrt(2*g*row['height_m'])
        height = 0.
        dwell = row['native']['dwell']
        for frame in range(1, RATE):
            height += (velocity-.5*g/RATE)/RATE
            velocity -= g/RATE
            if height <= 1e-12:
                break
        else:
            raise ValueError('Inconclusive. No return')
        duration = frame+row['transfer_frames']
        return dict(flight_frames=frame, duty=dwell/(dwell+frame),
                    pluck=dwell+duration, prepluck=self.advance(row['quadrant'],duration,block))


class BowTravelTrial:
    def __init__(self, measurement: BowTravelMeasurement, motion: BowMotion):
        self.measurement, self.motion = measurement, motion

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'Bow travel baseline mismatch')
        blocks = PROTOCOL['blocks']
        results = []
        for row in before['travel']:
            paths = [self.motion.travel(row['native'],row['start_mm'],block) for block in blocks]
            results.append(dict(task='MOVE17', before=row, observed=paths[0],
                                passed=all(p==row['target'] for p in paths)))
        for row in before['hands']:
            paired = [self.motion.hands(row,block) for block in blocks]
            got, ref = paired[0], row['target']
            load = math.dist(got['loads_n'],ref['loads_n'])
            ok = (all(item==got for item in paired) and load < 1e-9 and
                  abs(got['angle_rad']-ref['angle_rad']) < 1e-9 and
                  all(got[k]==ref[k] for k in ('travel_mm','conflicts','lead_frames')))
            results.append(dict(task='MOVE18', before=row, observed=got, load_error_n=load, passed=ok))
        for row in before['lifts']:
            lifts = [self.motion.lift(row,block) for block in blocks]
            got, ref = lifts[0], row['target']
            baseline = math.dist(row['reset'],ref['prepluck'])
            error = math.dist(got['prepluck'],ref['prepluck'])
            ok = (all(item==got for item in lifts) and got['flight_frames']==ref['flight_frames']
                  and got['pluck']==row['native']['pluck'] and abs(got['duty']-ref['duty'])<1e-9
                  and error<min(1e-9,baseline))
            results.append(dict(task='MOVE19', before=row, observed=got, reset_error=baseline,
                                state_error=error, reduction=baseline-error, passed=ok))
        verdicts = {task: 'verified' if all(r['passed'] for r in results if r['task']==task)
                    else 'refuted' for task in ('MOVE17','MOVE18','MOVE19')}
        return dict(study=PROTOCOL['id'], cases=results, verdicts=verdicts,
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    ribbon=self.motion.ribbon.implementation_id, solver=type(self.motion).__qualname__,
                    verdict='verified' if all(r['passed'] for r in results) else 'refuted')
