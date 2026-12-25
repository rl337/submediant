"""Back-propagate pressure and volume flow, then isolate a matched side port."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_vent_study import HZ, TUBE, Vent, VentMeasurement, reference, score


class VentSolver:
    implementation_id = 'parallel-vent-transfer-v1'

    def inlet(self, case: Vent):
        bore = case.bore()
        k = 2*np.pi*HZ/344
        lengths = np.diff([0., *bore.positions_m, TUBE.length_m])
        z = TUBE.impedance/case.areas()
        p, u = z[-1]/9, 1.
        phase = np.exp(-2j*k*bore.chimney_m)
        for i in reversed(range(len(z))):
            c, s = np.cos(k*lengths[i]), 1j*np.sin(k*lengths[i])
            p, u = c*p+z[i]*s*u, s*p/z[i]+c*u
            if i:
                fraction = case.openings()[i-1]
                for area, reflection in ((fraction, -phase), (1-fraction, phase)):
                    admittance = area*(bore.radius_m/TUBE.radius_m)**2/TUBE.impedance
                    u += p*admittance*(1-reflection)/(1+reflection)
        return p/(u+2j*np.pi*HZ*case.compliance_m3_pa*p)

    def pulse(self, distance_m, area):
        delay = round(distance_m*48000/343)
        incident = np.zeros(128)
        incident[delay] = 1.
        # Incoming main flow minus reflected flow supplies downstream and side flows.
        pressure = 2*incident/(2+area)
        returned = np.zeros_like(incident)
        returned[delay:] = (pressure-incident)[:-delay]
        indices = np.flatnonzero(returned)
        return dict(frame=int(indices[0]) if indices.size else None,
                    reflection=float(returned.min()), branch_flow=float((area*pressure).max()))


def level_changes(rows):
    changes = {}
    for factor in ('opening', 'taper', 'compliance_m3_pa'):
        for row in rows:
            inputs = row['inputs']
            if not inputs[factor]:
                continue
            control = next(r for r in rows if r['inputs']==dict(inputs, **{factor: 0.}))
            def levels(r):
                return np.linalg.norm(np.array(r['after']['extrema'])[:2, 1:], axis=1)
            row.setdefault('peak_change_db', {})[factor] = (
                20*np.log10(levels(row)/levels(control))).tolist()
        changes[factor] = max(abs(x) for r in rows for x in
                              r.get('peak_change_db', {}).get(factor, []))
    return changes


class VentTrial:
    def __init__(self, measurement: VentMeasurement, solver: VentSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        before = json.loads(raw)
        require(before == self.measurement.baseline(), 'Vent baseline mismatch')
        rows = before['cases']
        for row in rows:
            case = Vent(**row['inputs'])
            after = score(self.solver.inlet(case), reference(case))
            delta = np.array(after['extrema'])-np.array(row['target'])
            scale = np.linalg.norm(np.array(row['target'])[:, 1:], axis=1)
            row.update(after=after, delta_error=after['error']-row['before']['error'],
                       passed=bool(after['error'] <= 1e-8 and max(abs(delta[:, 0])) <= .5 and
                                   max(np.linalg.norm(delta[:, 1:], axis=1)/scale) <= 1e-7))
        changes = level_changes(rows)
        spectral = (all(r['passed'] for r in rows) and min(changes.values()) > .1 and
                    max(r['after']['error'] for r in rows) < max(r['before']['error'] for r in rows))
        pulses = before['pulses']
        for row in pulses:
            result = self.solver.pulse(row['distance_m'], row['side_area_ratio'])
            row.update(after=result, passed=(
                result['frame']==row['frame'] and
                all(abs(result[k]-row[k]) <= 1e-12 for k in ('reflection', 'branch_flow'))))
        timing = all(r['passed'] for r in pulses)
        return dict(**before, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    candidate=self.solver.implementation_id, max_change_db=changes,
                    spectral_pass=spectral, pulse_pass=timing,
                    verdict='verified' if spectral and timing else 'refuted')
