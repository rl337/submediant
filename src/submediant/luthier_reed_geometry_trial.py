"""Reed geometry trials. Preserve separate causes and score each independently."""
from hashlib import sha256
import json
from math import pi, sqrt, tau
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_reed_geometry_study import (
    BLADE_HZ, COMPLIANCE, DAMPING, FREQUENCIES, PROTOCOL, RHO, SPEED,
    ReedBore, ReedGeometryMeasurement, nodal, score,
)


class ReedGeometrySolver:
    def flow(self, area, psi, drop):
        effective = area/sqrt(1+psi*area**2)
        return effective*drop/sqrt(.5*RHO*abs(drop)) if drop else 0.

    def admittance(self, volume, blade, hz):
        ratio = hz/BLADE_HZ
        dynamic = blade/(1-ratio**2+2j*DAMPING*ratio)
        return 1j*tau*hz*(volume/(RHO*SPEED**2)+dynamic)

    def impedance(self, bore: ReedBore, opened: bool):
        # Propagate reflected waves from the foot and sum admittances at side ports.
        k = tau*FREQUENCIES/SPEED
        tubes = bore.sections()
        holes = bore.holes(opened)
        load = tubes[-1].impedance/9
        for i in reversed(range(len(tubes))):
            tube = tubes[i]
            z = tube.impedance
            reflection = (load-z)/(load+z)*np.exp(-2j*k*tube.length_m)
            load = z*(1+reflection)/(1-reflection)
            if i in holes:
                side, vent = holes[i]
                tangent = np.tan(k*side.length_m)
                admittance = 1j*(-1/tangent if vent else tangent)/side.impedance
                load = 1/(1/load+admittance)
        return load

    def pressure(self, flow, eta, x):
        dynamic = .5*RHO*(flow/(pi*.001**2))**2
        loss = eta*dynamic*(1-(1+x)**-3)/3
        return dynamic*(1-(1+x)**-4)-loss, loss


class ReedGeometryTrial:
    def __init__(self, measurement: ReedGeometryMeasurement, solver: ReedGeometrySolver):
        self.measurement, self.solver = measurement, solver

    def valves(self, rows):
        results = []
        for row in rows:
            area, psi, drop = row['area_m2'], row['psi_m4_inverse'], row['drop_pa']
            value = self.solver.flow(area,psi,drop)
            target = row['target_m3_s']
            error = abs(value/target-1)
            old = abs(row['baseline_m3_s']/target-1)
            correct = error<old if psi else abs(value/row['baseline_m3_s']-1)<=PROTOCOL['flow_relative']
            passed = (correct and error<=PROTOCOL['flow_relative'] and
                      value == -self.solver.flow(area,psi,-drop))
            results.append(dict(row,after_m3_s=value,relative_error=error,
                                relative_reduction=old-error,passed=passed))
        return results

    def storage(self, rows):
        results = []
        equal = {}
        for row in rows:
            hz = row['hz']
            blade, air = row['blade_m3_pa'], row['tip_m3']
            value = self.solver.admittance(air,blade,hz)
            scale = tau*hz*COMPLIANCE
            target = complex(*row['target'])
            old = abs(complex(*row['baseline'])-target)/scale
            error = abs(value-target)/scale
            if hz==BLADE_HZ and bool(blade)!=bool(air):
                equal[bool(blade)] = value/scale
            passed = error<=PROTOCOL['admittance_relative'] and (not blade or error<old)
            results.append(dict(row,after=[value.real,value.imag],normalized_error=error,
                                normalized_reduction=old-error,passed=passed))
        return results, abs(equal[True]-equal[False])

    def bores(self, rows):
        results = []
        for row in rows:
            bore = ReedBore(**row['inputs'])
            target = nodal(bore,row['opened'])
            after = score(self.solver.impedance(bore,row['opened']),target)
            gains = {k:row['baseline'][k]-after[k] for k in ('held_cents','relative_l2')}
            changed = row['inputs']!=rows[0]['inputs']
            passed = (after['relative_l2']<=PROTOCOL['impedance_relative'] and
                      max(map(abs,after['error_hz']))<=PROTOCOL['step_hz'] and
                      (not changed or min(gains.values())>0))
            results.append(dict(row,after=after,reduction=gains,passed=passed))
        return results

    def taps(self, rows):
        results = []
        for row in rows:
            eta, x = row['eta'], row['tap']
            rise, loss = self.solver.pressure(row['flow_m3_s'],eta,x)
            delta = abs(row['baseline_loss_pa']-row['loss_pa'])-abs(loss-row['loss_pa'])
            error = max(abs(rise-row['static_pa']),abs(loss-row['loss_pa']))
            passed = error<=PROTOCOL['pressure_pa']
            if x>0:
                previous = results[-1]
                passed &= (delta>0 and rise>previous['rise_pa'] and
                           (loss>previous['total_loss_pa'] if eta else abs(loss)<=PROTOCOL['pressure_pa']))
            results.append(dict(row,rise_pa=rise,total_loss_pa=loss,loss_error_reduction_pa=delta,
                                maximum_error_pa=error,passed=passed))
        return results

    def compare(self, raw):
        before = json.loads(raw)
        require(before==json.loads(json.dumps(self.measurement.baseline())), 'Reed geometry baseline mismatch')
        valves = self.valves(before['valves'])
        storage, separation = self.storage(before['storage'])
        bores = self.bores(before['bores'])
        taps = self.taps(before['taps'])
        checks = dict(P74a=separation>1 and all(r['passed'] for r in valves+storage),
                      P75b=all(r['passed'] for r in bores),P84a=all(r['passed'] for r in taps))
        return dict(before,valves=valves,storage=storage,resonance_separation=separation,
                    bores=bores,taps=taps,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(self.solver).__qualname__,
                    verdicts={k:'verified' if v else 'refuted' for k,v in checks.items()},
                    verdict='verified' if all(checks.values()) else 'refuted')
