"""P63a/P64a. Perturb the bell load and measure changed waves at the player."""
from hashlib import sha256
import json
from math import cos, exp, tau
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_locking_study import Line, LockingMeasurement, Player, PROTOCOL


class PressurePlayer:
    def response(self, player: Player):
        """Return fresh, causal pressure-to-pressure state for one launch."""
        omega = tau*player.lip_hz/PROTOCOL['rate']
        r = exp(-.12*omega) if omega else 0.
        previous = older = 0.

        def step(pressure):
            nonlocal previous, older
            value = player.gain*pressure+2*r*cos(omega)*previous-r*r*older
            older, previous = previous, value
            return value

        return step


class PressureLine:
    def trace(self, line: Line, bell, drive, response):
        delay = line.section_frames
        areas = line.areas()
        forward = np.zeros((len(drive)+delay, len(areas)))
        reverse = np.zeros_like(forward)
        for i, value in enumerate(drive):
            forward[i+delay, 0] = value+response(reverse[i, 0])
            for j in range(len(areas)-1):
                left, right = forward[i, j], reverse[i, j+1]
                pressure = 2*(left*areas[j]+right*areas[j+1])/(areas[j]+areas[j+1])
                reverse[i+delay, j] = pressure-left
                forward[i+delay, j+1] = pressure-right
            reverse[i+delay, -1] = bell*forward[i, -1]
        return np.array([reverse[:len(drive), 0], forward[delay:, 0]])


def onset(x):
    hits = np.flatnonzero(abs(x)>PROTOCOL['tolerance_pa'])
    return int(hits[0]) if hits.size else None


class LockingTrial:
    def __init__(self, measurement: LockingMeasurement, bore: PressureLine, driver: PressurePlayer):
        self.measurement, self.bore, self.driver = measurement, bore, driver

    def probe(self, line, drive, player=None):
        def run(bell):
            step = self.driver.response(player) if player else lambda incoming: 0.
            return self.bore.trace(line, bell, drive, step)
        low, high = map(run, PROTOCOL['bell'])
        incoming, outgoing = high-low
        require(np.isfinite(incoming).all() and np.isfinite(outgoing).all(), 'Invalid waves')
        return incoming, outgoing

    def compare(self, evidence):
        before = json.loads(evidence)
        require(before==self.measurement.baseline(), 'P64 baseline mismatch')
        rate = PROTOCOL['rate']
        controls = []
        for control in before['controls']:
            t = np.arange(rate//25)/rate
            drive = control['amplitude_pa']*np.sin(tau*PROTOCOL['command_hz']*t)
            for delay in (6, 8):
                incoming, outgoing = self.probe(Line(delay, 0.), drive)
                controls.append(dict(**control, section_frames=delay, arrival=onset(incoming),
                                     response=onset(outgoing), passed=control['pressure_claim']
                                     and onset(incoming)==10*delay+1 and onset(outgoing) is None))
        rows = []
        for case in before['cases']:
            target = case['target']
            start = target['frame']
            drive = np.zeros(start+PROTOCOL['echo_frames'])
            drive[0] = PROTOCOL['launch_pa']
            line, player = Line(**case['line']), Player(**case['player'])
            incoming, outgoing = self.probe(line, drive, player)
            x, y = incoming[start:], outgoing[start:]
            error = float(max(max(abs(x-target['incoming'])), max(abs(y-target['outgoing']))))
            passed = (onset(incoming)==onset(outgoing)==start and
                      error<=PROTOCOL['tolerance_pa'] and error<case['serial_error'])
            rows.append(dict(before=case, arrival=onset(incoming), response=onset(outgoing),
                             incoming=x.tolist(), outgoing=y.tolist(), error=error,
                             reduction=case['serial_error']-error, passed=passed))
        lip = all(r['passed'] for r in rows if r['before']['player']['lip_hz'])
        sine = lip and all(r['passed'] for r in controls)
        reciprocal = all(r['passed'] for r in rows)
        return dict(study=PROTOCOL['id'], cases=rows, controls=controls,
                    bore=type(self.bore).__qualname__, player=type(self.driver).__qualname__,
                    verdicts=dict(P63a='verified' if sine else 'refuted',
                                  P64a='verified' if reciprocal else 'refuted'),
                    verdict='verified' if sine and reciprocal else 'refuted',
                    baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
