"""MOVE22, XK12 and P38a. Independent hand clocks, section twist and beam shapes."""
from hashlib import sha256
import json
from math import cos, exp, pi
from pathlib import Path

from .component_model import RATE, require
from .luthier_grip_study import GripMeasurement, PROTOCOL, Transition
from .luthier_reach_trial import StraightReach
from .xylophone_runtime import shape_weight


class GripSolver:
    def __init__(self, reach: StraightReach):
        self.reach = reach

    def move(self, move: Transition):
        side = 1 if move.alternate else -1
        travel = move.target_mm+side*(move.span_mm//2-160)
        recovery = PROTOCOL['recovery_frames']
        ready = max(self.reach.duration((mm,0,0),RATE,speed,recovery) for mm,speed in (
            (travel,PROTOCOL['travel_mm_s']),
            (move.span_mm-move.first_span_mm,PROTOCOL['span_mm_s'])))
        if move.alternate:
            ready -= recovery
        # Both grips open toward their inner tips. The initial gap is safe
        # and monotone linear motion makes the final tip gap sufficient.
        collision = side*move.target_mm-move.first_mm < PROTOCOL['clearance_mm']
        accepted = not collision and ready<=move.gap_frames
        energy = 1.
        outer = move.target_mm+side*move.span_mm
        if accepted and move.span_mm and outer==move.first_mm:
            decay = exp(-PROTOCOL['loss_per_s']/RATE)
            for _ in range(round(PROTOCOL['damp_s']*RATE)):
                energy *= decay
        return dict(accepted=accepted,collision=collision,ready_frames=ready,remaining=energy)

    def velocity(self, strike_mm, pickup_mm):
        mass = 2*PROTOCOL['rail_kg']
        inertia = mass*(PROTOCOL['rail_mm']*.001)**2
        bending = PROTOCOL['impulse_ns']/mass
        spin = PROTOCOL['impulse_ns']*strike_mm*.001/inertia
        symmetric, torsion = PROTOCOL['mode_hz']
        return [bending*cos(2*pi*symmetric*n/RATE)+spin*pickup_mm*.001*cos(2*pi*torsion*n/RATE)
                for n in range(PROTOCOL['samples'])]

    def weight(self, beta, position):
        return shape_weight(beta,position)


def peak(a,b):
    return max(abs(x-y) for x,y in zip(a,b,strict=True))


class GripTrial:
    def __init__(self, measurement: GripMeasurement, solver: GripSolver):
        self.measurement, self.solver = measurement, solver

    def movement(self, rows):
        for row in rows:
            after = self.solver.move(Transition(**row['inputs']))
            target = row['target']
            old = int(row['before']['accepted']!=target['accepted'])
            new = int(after['accepted']!=target['accepted'])
            row.update(after=after,acceptance_error_delta=new-old,
                       ready_delta_frames=after['ready_frames']-row['before']['ready_frames'],
                       energy_delta=after['remaining']-row['before']['remaining'],
                       passed=not new and after['collision']==target['collision']
                       and after['ready_frames']==target['ready_frames']
                       and abs(after['remaining']-target['remaining'])<=PROTOCOL['tolerance'])
        return (all(r['passed'] for r in rows) and sum(r['acceptance_error_delta'] for r in rows)<0
                and any(r['after']['collision'] for r in rows)
                and any(r['after']['remaining']<1 for r in rows))

    def section(self, rows):
        signals = {}
        tolerance = PROTOCOL['tolerance']
        for row in rows:
            key = row['strike_mm'], row['pickup_mm']
            signal = signals[key] = self.solver.velocity(*key)
            old, new = (peak(y,row['target']) for y in (row['before'],signal))
            row.update(after=signal,old_error_m_s=old,error_m_s=new,error_delta_m_s=new-old)
        for row in rows:
            x,p = row['strike_mm'], row['pickup_mm']
            positive, negative = signals[x,p],signals[-x,p]
            even = [(a+b)/2 for a,b in zip(positive,negative,strict=True)]
            odd = peak(positive,negative)/2
            row.update(even_error_m_s=peak(even,row['before']),odd_peak_m_s=odd,
                       passed=row['error_m_s']<=tolerance and peak(even,row['before'])<=tolerance
                       and (odd>tolerance if p else odd<=tolerance))
        return (all(r['passed'] for r in rows) and
                max(r['error_m_s'] for r in rows)<max(r['old_error_m_s'] for r in rows))

    def nodal(self, rows):
        for row in rows:
            after = self.solver.weight(row['beta'],row['position'])
            old, new = abs(row['before']-row['target']),abs(after-row['target'])
            row.update(after=after,old_error=old,error=new,error_delta=new-old,
                       passed=new<=PROTOCOL['weight_tolerance'])
        for mode in {r['mode'] for r in rows}:
            group = [r for r in rows if r['mode']==mode]
            if max(r['error'] for r in group)>=max(r['old_error'] for r in group):
                return False
        return all(r['passed'] for r in rows)

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'MOVE22 evidence mismatch')
        checks = dict(MOVE22=self.movement(before['moves']), XK12=self.section(before['sections']),
                      P38a=self.nodal(before['nodes']))
        return dict(before,implementation=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdicts={k:'verified' if ok else 'refuted' for k,ok in checks.items()},
                    verdict='verified' if all(checks.values()) else 'refuted')
