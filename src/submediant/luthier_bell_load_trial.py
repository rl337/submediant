"""Compact bell loads and a downstream microphone with optional resonance."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.special import j1, struve

from .component_model import require
from .luthier_holes_study import FingeredBore
from .luthier_holes_trial import HolesSolver
from .luthier_bell_load_study import (
    BellLoadMeasurement, HZ, K, LIMITS, PROTOCOL, TUBE, X, digest, matrices, pulse, score)


class BellLoadSolver:
    def __init__(self, bore: HolesSolver):
        self.bore = bore

    def terminal(self, kind):
        if kind=='release':
            return np.zeros_like(X)
        if kind=='unflanged':
            reflection = -np.exp(-.5*X**2-2j*.6133*X)
            return (1+reflection)/(1-reflection)
        require(kind=='baffled','Unknown boundary')
        return 1-j1(2*X)/X + 1j*struve(1,2*X)/X

    def observe(self, kind, distance, colour):
        p,u = self.bore.inlet(FingeredBore(TUBE,(),()),HZ,self.terminal(kind)*TUBE.impedance)
        # The terminal flow used by inlet is 1. Normalize to a unit forward wave.
        flow = 2/(p+TUBE.impedance*u)
        microphone = 1j*1.2*HZ*flow*np.exp(-1j*K*distance)/distance
        if colour:
            x = HZ/PROTOCOL['filter_hz']
            microphone /= 1-x*x+1j*x/PROTOCOL['quality']
        return p/u/TUBE.impedance,microphone

    def admissible(self, z):
        return bool(np.max(abs(z-z.T))<=1e-12 and
                    np.linalg.eigvalsh((z+z.conj().T)/2)[0]>=-1e-12)

    def mutual(self, kd, order):
        nodes, weights = np.polynomial.legendre.leggauss(order)
        resistance = np.cos(kd[:,None]*nodes)@weights/2
        return resistance + 1j*np.cos(kd)/kd


def exterior(solver, before):
    """Symmetric compact sources in a common half-space, scaled by self resistance."""
    p = PROTOCOL
    checks = [solver.admissible(z) for z in matrices()]
    low, high = p['mutual_kd']
    kd = np.linspace(low,high,257)
    exact = 1j*np.exp(-1j*kd)/kd
    angular = [float(max(abs(solver.mutual(kd,n)-exact))) for n in p['quadrature_orders']]
    errors = []
    for count in p['intervals']:
        grid = np.linspace(low,high,count+1)
        coupling = solver.mutual(grid,p['quadrature_orders'][-1])
        errors.append(float(max(abs(np.interp(kd,grid,coupling)-exact))))
    mutual = solver.mutual(kd,p['quadrature_orders'][-1])
    ka = kd/p['separation_radii']
    diagonal = 1+1j*16/(3*np.pi*ka)
    admissible = all(solver.admissible(np.array([[d,m],[m,d]]))
                     for d,m in zip(diagonal,mutual,strict=True))
    passed = (checks==before['reference'] and checks!=before['diagonal_only'] and admissible
              and angular[-1]<angular[1]<angular[0] and angular[-1]<=p['max_angular_error']
              and errors[-1]<errors[1]<errors[0] and errors[-1]<=p['max_grid_error'])
    return dict(checks=checks, admissible=admissible, angular_errors=angular,
                frequency_errors=errors, passed=passed)


class BellLoadTrial:
    def __init__(self, measurement: BellLoadMeasurement, solver: BellLoadSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before, 'WIND08 evidence mismatch')
        rows, pulses = [], []
        for kind in LIMITS:
            z,_ = self.solver.observe(kind,1.,False)
            previous = before['controls'][kind]
            new = score(z,kind)
            change = {k:new[k]-previous[k] for k in ('resistance_error','reactance_error')}
            passes = all(change[k]<0 and new[k]<=.01 for k in change)
            rows.append(dict(kind=kind, after=new, delta=change,
                             passed=passes and new['peak_reflection']<=1+1e-12))
            pulses.append(pulse((z-1)/(z+1)))
        deltas = [float(np.linalg.norm(a-b)/np.linalg.norm(a))
                  for i,a in enumerate(pulses) for b in pulses[i+1:]]
        z,near = self.solver.observe('baffled',1.,False)
        moved,far = self.solver.observe('baffled',2.,False)
        coloured,filtered = self.solver.observe('baffled',1.,True)
        propagation = float(max(abs(2*far*np.exp(1j*K)/near-1)))
        contrast = float(np.ptp(20*np.log10(abs(filtered/near))))
        matrix = exterior(self.solver,before)
        load = (min(deltas)>PROTOCOL['min_pulse_delta'] and
                len({row['after']['inlet_sha256'] for row in rows})==3)
        verdicts = {k:'verified' if v else 'refuted' for k,v in {
            'P62a':all(row['passed'] for row in rows),
            'P58a':matrix['passed'],
            'WIND08':load and np.array_equal(moved,z) and propagation<=1e-10 and matrix['admissible'],
            'P75a':np.array_equal(coloured,z) and contrast>=6}.items()}
        return dict(before, cases=rows, pulse_deltas=deltas, propagation_error=propagation,
                    colour_span_db=contrast, exterior=matrix, verdicts=verdicts,
                    inlet_hashes=[digest(v) for v in (z,moved,coloured)],
                    observed_hashes=[digest(v) for v in (near,far,filtered)],
                    verdict='verified' if all(v=='verified' for v in verdicts.values()) else 'refuted',
                    implementation=type(self.solver).__qualname__, baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
