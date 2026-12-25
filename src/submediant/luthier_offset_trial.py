"""P69. Separate signed jet calibration from the downstream filter state."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from math import atanh, isfinite, tanh
from pathlib import Path

from .component_model import require
from .luthier_offset_study import OffsetMeasurement, PROTOCOL


@dataclass(frozen=True)
class JetSettings:
    law: str
    scale: float
    offset: float
    allpass: float | None

    def __post_init__(self):
        require(self.law in ('tanh', 'cubic'), 'Unsupported transfer law')
        require(isfinite(self.scale) and self.scale > 0 and isfinite(self.offset),
                'Invalid jet scale or offset')
        require(self.allpass is None or abs(self.allpass) < 1, 'Unstable allpass')

    def transfer(self, x):
        def f(u):
            return tanh(u) if self.law=='tanh' else u-u**3/3
        return f(self.scale*x+self.offset)-f(self.offset)


class OffsetSolver:
    def restore(self, snapshot):
        return JetSettings(**json.loads(snapshot))

    def estimate_tanh(self, x, positive, negative):
        """Recover normalized bias from opposite deflections after DC subtraction."""
        require(isfinite(x) and x > 0 and positive > 0 > negative, 'Unresolved jet pair')
        value = -(positive+negative)/(positive-negative)/tanh(x)
        require(abs(value) < 1, 'Unresolved jet offset')
        return atanh(value)

    def echo(self, settings: JetSettings, delay):
        # Total path combines the prescribed bore return and the next jet transit.
        start = 2*delay+37
        trace = [0.]*(start+PROTOCOL['echo_samples'])
        a = settings.allpass
        previous = filtered = 0.
        for i in range(delay, len(trace)):
            drive = PROTOCOL['deflection'] if i==delay else 0.
            if i >= delay+37:
                returned = PROTOCOL['reflection']*trace[i-delay-37]
                filtered = returned if a is None else previous+a*(returned-filtered)
                previous = returned
                drive += filtered
            trace[i] = settings.transfer(drive)
        return trace[start:]


def error(values, reference):
    return max(abs(x-y) for x, y in zip(values, reference, strict=True))


class OffsetTrial:
    def __init__(self, measurement: OffsetMeasurement, solver: OffsetSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        baseline = json.loads(raw)
        require(baseline==self.measurement.baseline(), 'P69 baseline mismatch')
        tol = PROTOCOL['tolerance']
        drive = PROTOCOL['deflection']
        rows, even_terms, centered = [], {}, {}
        for case in baseline['cases']:
            spec = JetSettings(**case['settings'])
            restored = self.solver.restore(json.dumps(asdict(spec), allow_nan=False))
            pair = [spec.transfer(x) for x in (drive, -drive)]
            even = sum(pair)/2
            x = drive*spec.scale
            estimate = (self.solver.estimate_tanh(x, *pair) if spec.law=='tanh'
                        else -even/(x*x))
            even_terms[spec.law, spec.scale, spec.offset] = even
            if spec.offset==0 and spec.scale==1:
                centered[spec.law] = pair[0]
            echoes = []
            bypass = spec==JetSettings('tanh', 1., 0., None)
            for native in baseline['native']:
                echo = self.solver.echo(restored, native['delay'])
                echoes.append(dict(delay=native['delay'], echo=echo,
                                   previous=error(native['echo'], case['echo']),
                                   current=error(echo, case['echo']),
                                   parity=not bypass or (pair==native['pair'] and echo==native['echo'])))
            rows.append(dict(settings=asdict(restored), preserved=restored==spec,
                             pair=pair, previous=error(baseline['native'][0]['pair'], case['pair']),
                             current=error(pair, case['pair']), estimated_offset=estimate,
                             offset_error=abs(estimate-spec.offset), even=even, echoes=echoes))
        reversal = all((abs(v)<=tol if b==0 else v*b<0 and
                        abs(v+even_terms[law, scale, -b])<=tol)
                       for (law, scale, b), v in even_terms.items())
        separation = abs(centered['tanh']-centered['cubic'])
        def improves(data):
            peak = max(r['current'] for r in data)
            return peak <= tol and peak < max(r['previous'] for r in data)
        symmetry = (reversal and separation>.001 and improves(rows)
                    and all(r['offset_error']<=tol for r in rows))
        echoes = [e for r in rows for e in r['echoes']]
        feedback = (all(r['preserved'] for r in rows)
                    and all(e['parity'] for e in echoes) and improves(echoes))
        verdicts = {key:'verified' if passed else 'refuted'
                    for key, passed in [('P69a', symmetry), ('P69b', feedback)]}
        return dict(study=PROTOCOL['id'], cases=rows, separation=separation,
                    implementation=type(self.solver).__qualname__, verdicts=verdicts,
                    verdict='verified' if symmetry and feedback else 'refuted',
                    baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
