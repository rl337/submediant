"""XK04 and XK05. Separate core loss from reciprocal bridge work."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_piano_scale_study import (
    MASS, OMEGA, PROTOCOL, SHORTENING, SPRING, SUPPORT, TIME,
    PianoScaleMeasurement, doubled_n, errors,
)


class PianoScaleSolver:
    def excess(self, frequency, ratio):
        bend = ratio*np.arange(1, 9)**2
        return np.pi*frequency*PROTOCOL['loss_tangent']*bend/(1+bend)

    def trajectory(self, speed):
        # Canonical momenta for the wire and the moving axial support.
        def flow(state):
            q, momentum, z, support_momentum = state
            reaction = SPRING*(z+SHORTENING*q*q)
            return np.array([momentum/MASS, -q*(MASS*OMEGA**2+2*SHORTENING*reaction),
                             support_momentum/SUPPORT, -reaction])

        state = np.array([0., MASS*speed, 0., 0.])
        step = TIME[1]/4
        samples = np.empty((4, len(TIME)))
        for i in range(len(TIME)):
            samples[:, i] = state
            for _ in range(4):
                a = flow(state)
                b = flow(state+step*a/2)
                c = flow(state+step*b/2)
                d = flow(state+step*c)
                state += step*(a+2*b+2*c+d)/6
        q, momentum, z, support_momentum = samples
        reaction = SPRING*(z+SHORTENING*q*q)
        transverse = .5*(momentum**2/MASS+MASS*(OMEGA*q)**2)
        axial = .5*(support_momentum**2/SUPPORT+reaction**2/SPRING)
        return reaction, transverse, axial


class PianoScaleTrial:
    def __init__(self, measurement: PianoScaleMeasurement, solver: PianoScaleSolver):
        self.measurement, self.solver = measurement, solver

    def wire(self, row):
        p = PROTOCOL
        frequency = np.array(row['partials_hz'])
        excess = self.solver.excess(frequency, row['stiffness_ratio'])
        rate = row['free_per_s']+excess
        target = np.array(row['reference_per_s'])
        prior = float(max(abs(row['free_per_s']-target)))
        error = float(max(abs(rate-target)))
        pitch = float(max(abs(1200*np.log2(frequency/row['reference_hz']))))
        ok = (pitch<p['pitch_limit_cents'] and error<min(prior, p['rate_limit_per_s'])
              and abs(1200*np.log2(frequency[0]/p['fundamental_hz']))<1e-8
              and abs(row['density_kg_m']-p['density_kg_m'])<1e-12)
        return dict(row, rate_per_s=rate.tolist(), excess_per_s=excess.tolist(),
                    stretch_cents=float(1200*np.log2(frequency[-1]/(8*frequency[0]))),
                    pitch_error_cents=pitch, rate_error_per_s=error,
                    reduction_per_s=prior-error, passed=bool(ok))

    def axial(self, row):
        p = PROTOCOL
        force, transverse, axial = self.solver.trajectory(row['velocity_m_s'])
        target = np.array(row['reference_transverse_j'])
        error = errors(force, transverse, np.array(row['reference_force_n']), target)
        reduction = {k: row['before'][k]-v for k, v in error.items()}
        drift = float(max(abs((transverse+axial)/target[0]-1)))
        fraction = float(max(axial)/target[0])
        peak = doubled_n(force)
        ok = (min(reduction.values())>0 and max(error.values())<p['trajectory_limit']
              and drift<p['energy_limit'] and fraction>p['minimum_transfer']
              and min(peak, row['quadratic_peak_n'])>p['minimum_peak_n'])
        return dict(row, error=error, reduction=reduction, energy_drift=drift,
                    peak_transfer=fraction, force_peak_n=peak, passed=ok)

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'Piano scale baseline mismatch')
        wires = [self.wire(r) for r in before['wires']]
        axial = [self.axial(r) for r in before['axial']]
        sweep = self.measurement.damper.compare(json.dumps(before['damper']).encode())
        pads = [r for r in sweep['cases'] if r['before']['pad']['pedal']==.5]
        require([r['before']['pad']['position'] for r in pads]==[.5, .25, .125],
                'Incomplete HIT05 sweep')
        a, b, c = [r['rates_per_s'][3] for r in pads]
        locations = all(r['passed'] for r in pads) and c>max(a, b) and abs(a-b)<1e-6
        rigidity = all(r['passed'] for r in wires) and all(
            lo['stretch_cents']<hi['stretch_cents'] and lo['excess_per_s'][-1]<hi['excess_per_s'][-1]
            for lo, hi in zip(wires, wires[1:]))
        coupling = all(r['passed'] for r in axial)
        checks = dict(XK04=rigidity, XK05=coupling, P02c=rigidity and coupling and locations)
        verdicts = {k:'verified' if v else 'refuted' for k, v in checks.items()}
        return dict(before, wires=wires, axial=axial, damper=pads, locations=locations,
                    implementation=type(self.solver).__qualname__, damper_solver=sweep['implementation'],
                    baseline_sha256=sha256(raw).hexdigest(), trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdicts=verdicts, verdict=verdicts['P02c'])
