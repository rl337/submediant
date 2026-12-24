"""WIND01 candidate. Propagate terminal pressure and flow through a lossless duct."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_bore_study import BoreMeasurement, CASES, HZ, PROTOCOL, metrics


class BoreSolver:
    implementation_id = 'cylinder-transfer-matrix-v1'

    def solve(self, tube, hz):
        area = np.pi * tube.radius_m**2
        characteristic = 344 * 1.2 / area
        load = characteristic / 9
        theta = 2 * np.pi * hz * tube.length_m / 344
        c, s = np.cos(theta), 1j * np.sin(theta)
        return (c * load + characteristic * s) / (s * load / characteristic + c)


def encode(z, columns):
    if columns == 'real-imag':
        a, b = z.real, z.imag
    else:
        a, b = abs(z), np.angle(z, deg=columns == 'magnitude-deg')
    return '\n'.join(f'{f} {x:.17g} {y:.17g}' for f, x, y in zip(HZ, a, b))


class BoreTrial:
    def __init__(self, measurement: BoreMeasurement, solver: BoreSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        baseline = json.loads(raw)
        require(baseline == self.measurement.baseline(), 'Incompatible WIND01 evidence')
        reader = self.measurement.reader
        try:
            reader.read('200 1 0', None)
        except ValueError:
            rejected = True
        else:
            rejected = False
        cases, responses = [], []
        for tube, source in zip(CASES, baseline['cases']):
            target = np.array(source['real']) + 1j*np.array(source['imag'])
            z = self.solver.solve(tube, HZ)
            require(np.all(abs(z) > 0), "Undefined phase at zero impedance")
            observations = {'direct': metrics(z, target)}
            for columns in ('real-imag', 'magnitude-deg', 'magnitude-rad'):
                hz, decoded = reader.read(encode(z, columns), columns)
                require(np.array_equal(hz, HZ), 'Changed frequency grid')
                observations[columns] = metrics(decoded, target)
            passed = all(m['peaks_hz'] == source['peaks_hz'] and
                         m['max_complex_error'] <= PROTOCOL['max_complex_error'] and
                         m['max_phase_rad'] <= PROTOCOL['max_phase_rad']
                         for m in observations.values())
            cases.append(dict(inputs=source['inputs'], target_sha256=source['target_sha256'],
                              deltas_from_analytic=observations, passed=passed))
            responses.append(z)
        ratio_error = float(max(abs(responses[1] - .25*responses[0]) / abs(responses[0])))
        passed = rejected and all(c['passed'] for c in cases) and ratio_error <= PROTOCOL['max_ratio_error']
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(raw).hexdigest(),
                    implementation=self.solver.implementation_id, cases=cases,
                    area_ratio_error=ratio_error, ambiguous_rejected=rejected,
                    verdict='verified' if passed else 'refuted')
