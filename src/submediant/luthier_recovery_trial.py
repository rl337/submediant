"""MOVE12 and MOVE26. Schedule physical closure and carry effort across blocks."""
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
import json
from math import ceil, exp
from pathlib import Path

from .component_model import RATE, require
from .luthier_pedal_study import Closure
from .luthier_pedal_trial import PedalMotion
from .luthier_rebound_study import Stroke
from .luthier_rebound_trial import ReboundSolver
from .luthier_recovery_study import PROTOCOL, RecoveryMeasurement, voices


class RecoverySolver:
    def __init__(self, pedal: PedalMotion, rebound: ReboundSolver):
        self.pedal, self.rebound = pedal, rebound

    def travel(self, speed, hold):
        motion = self.pedal.run(Closure(speed, 1., hold, True), RATE)
        return round(motion['contact_ms'] * RATE / 1000)

    def hat(self, inputs):
        hold = inputs['hold_ms']
        close = PROTOCOL['press'] + self.travel(inputs['speed_m_s'], hold)
        return voices(inputs['strike'], close, close + hold * RATE // 1000)

    def deposit(self, distance):
        return distance * PROTOCOL['dose_per_m'] / 1000

    def bout(self, moves, gap_ms, block):
        states = {}
        span = gap_ms * RATE // 1000
        recovery = PROTOCOL['recovery_frames']
        tau = PROTOCOL['relaxation_ms'] * RATE / 1000
        for _, commands in groupby(moves, key=lambda m: m['frame'] // block):
            for move in commands:
                frame, hand, distance = move['frame'], move['hand'], move['distance_mm']
                last, previous = states.get(hand, (0, 0.))
                load = previous * exp(-(frame - last) / tau)
                speed = PROTOCOL['initial_speed_mm_s'] / (1 + load)
                stroke = Stroke(PROTOCOL['drive_m_s'] / (1 + load), 0.)
                response = self.rebound.solve(stroke)
                states[hand] = frame, load + self.deposit(distance)
                yield dict(range_mm=speed * (span - recovery) / RATE,
                           late_frames=max(0, recovery + ceil(distance * RATE / speed) - span),
                           apex_m=response['height_m'], impulse_ns=response['first_ns'])


def errors(row, key):
    return {k: row[key][k] - target for k, target in row['target'].items()}


def misses(row, key):
    return any(abs(v) > (0 if k == 'late_frames' else PROTOCOL['tolerance'])
               for k, v in errors(row, key).items())


def verdict(passed):
    return 'verified' if passed else 'refuted'


class RecoveryTrial:
    def __init__(self, measurement: RecoveryMeasurement, solver: RecoverySolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw) == base, 'Recovery evidence mismatch')
        hats, bouts = base['hats'], base['bouts']
        for row in hats:
            row['observed'] = self.solver.hat(row['inputs'])
        hat_errors = {key: sum(r[key] != r['target'] for r in hats)
                      for key in ('before', 'observed')}
        impulses = defaultdict(dict)
        stable = True
        for bout in bouts:
            moves = [r['move'] for r in bout['rows']]
            first, second = [list(self.solver.bout(moves, bout['gap_ms'], block))
                             for block in PROTOCOL['blocks']]
            stable &= first == second
            for row, observed in zip(bout['rows'], first, strict=True):
                row['observed'] = observed
                row['change'] = {k: v - row['before'][k] for k, v in observed.items()}
                row['error'] = errors(row, 'observed')
                if row['move']['index'] == PROTOCOL['bout_length']:
                    key = bout['gap_ms'], bout['mirrored'], row['move']['hand']
                    impulses[key][bout['rest_ms']] = observed['impulse_ns']
        increasing = all(v[0] < v[240] < v[960] for v in impulses.values())
        movement_errors = {key: sum(misses(r, key) for b in bouts for r in b['rows'])
                           for key in ('before', 'observed')}
        results = dict(MOVE12=verdict(hat_errors['before'] > hat_errors['observed'] == 0),
                       MOVE26=verdict(movement_errors['before'] > movement_errors['observed'] == 0
                                      and increasing and stable))
        return dict(**base, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    solver=type(self.solver).__qualname__, hat_errors=hat_errors,
                    movement_errors=movement_errors, partitions_equal=stable,
                    rest_increases_impulse=increasing, verdicts=results,
                    verdict=verdict(all(v == 'verified' for v in results.values())))
