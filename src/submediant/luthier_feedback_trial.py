"""AIR09. Keep the operator clock independent of host buffer boundaries."""
from dataclasses import dataclass
from hashlib import sha256
import json
from math import sin, tau
from statistics import mean

import numpy as np

from .component_model import require
from .luthier_feedback_study import COUNT, FeedbackMeasurement, PROTOCOL, TARGET, analytic, blocks, ratio_db


@dataclass
class OperatorState:
    carrier: int = 0
    modulator: int = 0
    old: float = 0.
    recent: float = 0.
    gain: float = 1/16
    tick: int = 0
    step: float = 1/512

    def advance(self):
        self.carrier = (self.carrier + 223) % COUNT
        self.modulator = (self.modulator + 31) % COUNT


class OperatorPair:
    def block_start(self, state: OperatorState):
        """Host partitions leave both clocks running."""

    def probe(self, partition, feedback, interpolate=True):
        state = OperatorState()
        path = np.empty((COUNT, 7))
        for block in blocks(partition):
            self.block_start(state)
            for i in block:
                if interpolate:
                    state.gain += state.step
                elif state.tick == 0:
                    state.gain += state.step*64
                phase = state.modulator/COUNT + feedback*(state.old+state.recent)/2
                state.old, state.recent = state.recent, state.gain*sin(tau*phase)
                output = sin(tau*(state.carrier/COUNT+state.recent))
                path[i] = (state.carrier, state.modulator, state.old, state.recent,
                           state.gain, state.tick, output)
                state.advance()
                state.tick = (state.tick+1) % 64
                if not state.tick:
                    state.step *= -1
        return path

    def retrigger(self, gap, reset):
        state = OperatorState()
        for _ in range(64+gap):
            state.advance()
        if reset:
            state.carrier = 0
        return state.carrier/COUNT


class FeedbackTrial:
    def __init__(self, measurement: FeedbackMeasurement, pair: OperatorPair):
        self.measurement = measurement
        self.pair = pair

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw) == base, 'AIR09 evidence mismatch')
        rows = []
        for control in base['control']:
            partition = control['blocks']
            direct_error = float(np.max(abs(self.pair.probe(partition, 0)[:, -1]-analytic())))
            path = self.pair.probe(partition, .5)
            ratio = ratio_db(path[:, -1])
            error = abs(ratio-TARGET)
            rows.append(dict(control=control, ratio_db=ratio, error_db=error,
                             delta_db=error-control['error_db'], direct_error=direct_error,
                             path_sha256=sha256(path.tobytes()).hexdigest()))
        sync = []
        for reset in (False, True):
            for gap in base['gaps']:
                target = 0. if reset else ((64+gap)*223/COUNT) % 1
                phase = self.pair.retrigger(gap, reset)
                sync.append(dict(reset=reset, gap=gap, phase=phase, error=abs(phase-target)))
        passed = (len({r['path_sha256'] for r in rows}) == 1
                  and all(r['error_db'] < PROTOCOL['max_error_db'] and
                          r['direct_error'] < PROTOCOL['max_direct_error'] for r in rows)
                  and mean(r['delta_db'] for r in rows) < 0
                  and max(s['error'] for s in sync) < PROTOCOL['max_sync_error_cycles'])
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.pair).__qualname__, cases=rows, sync=sync,
                    held_gain_db=ratio_db(self.pair.probe([64], .5, interpolate=False)[:, -1]),
                    verdict='verified' if passed else 'refuted')
