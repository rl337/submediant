"""P82a dimensional checks and synthetic P78a/P79a piecewise wire trial."""
from hashlib import sha256
import json
from math import cos, exp, pi, sin, sqrt
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from .component_model import require
from .luthier_piano_wire_study import (
    CORE, DRIVE, LENGTH, MASS, PROTOCOL, RATIOS, RIGIDITY, PianoWireConfig,
    PianoWireMeasurement, ScaleEntry, cents, errors, hz, relative, response, uniform,
)


def basis(length, mass, rigidity, tension, omega, x):
    """Columns propagate sin, cos and two end-local evanescent fields."""
    load = mass*omega**2
    k = sqrt(2*load/(tension+sqrt(tension**2+4*rigidity*load)))
    q = sqrt(k*k+tension/rigidity)
    y = np.array([sin(k*x),cos(k*x),exp(-q*x),exp(q*(x-length))])
    slope = np.array([k*y[1],-k*y[0],-q*y[2],q*y[3]])
    second = np.array([-k*k,-k*k,q*q,q*q])
    return np.array([y,slope,rigidity*second*y,(tension-rigidity*second)*slope])


def system(sections, tension, omega):
    """Enforce two pinned ends and four shared observables per interface."""
    ends = [(basis(*section,tension,omega,0.),basis(*section,tension,omega,section[0]))
            for section in sections]
    matrix = np.zeros((12,12))
    matrix[:2,:4] = ends[0][0][[0,2]]
    matrix[-2:,-4:] = ends[-1][1][[0,2]]
    for i in range(2):
        matrix[2+4*i:6+4*i,4*i:8+4*i] = np.hstack((ends[i][1],-ends[i+1][0]))
    return matrix, ends


class PianoWireSolver:
    def audit(self, entry: ScaleEntry):
        line = entry.density_kg_m3*pi*entry.diameter_m**2/4
        force = entry.weighed_kg_m*(2*entry.length_m*hz(entry.key))**2
        force -= RIGIDITY*(pi/entry.length_m)**2
        mass_error = abs(line/entry.weighed_kg_m-1)
        tension_error = abs(force/entry.tension_n-1)
        return dict(mass_error=mass_error, tension_error=tension_error,
                    accepted=entry.in_range() and max(mass_error,tension_error)<=PROTOCOL['relative_audit_limit'])

    def scale(self, entry: ScaleEntry):
        return uniform(entry.key,entry.weighed_kg_m,CORE)

    def section(self, start):
        sections = [(LENGTH*start/16,MASS,RIGIDITY),
                    (.75*LENGTH,1.6*MASS,1.4*RIGIDITY),
                    (LENGTH*(4-start)/16,MASS,RIGIDITY)]
        omega = 2*pi*hz(39)
        tension = brentq(lambda t: np.linalg.det(system(sections,t,omega)[0]),400.,1100.)
        load = np.zeros(12)
        load[0] = DRIVE
        states, gaps = [], []
        for ratio in RATIOS:
            matrix, ends = system(sections,tension,ratio*omega)
            coefficients = np.linalg.solve(matrix,load).reshape(3,4)
            left, right = [(ends[0][1]@coefficients[0],ends[1][0]@coefficients[1]),
                           (ends[1][1]@coefficients[1],ends[2][0]@coefficients[2])]
            gaps.append([abs(a-b) for a,b in (left,right)])
            states.append((left[0][0],right[0][0],ends[-1][1][3]@coefficients[-1]))
        return dict(response(tension,sum(l*m for l,m,_ in sections),states),
                    max_join_gaps=np.max(gaps,axis=0).tolist())


class PianoWireTrial:
    def __init__(self, measurement: PianoWireMeasurement, solver: PianoWireSolver):
        self.measurement = measurement
        self.solver = solver

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw)==before,'Piano wire baseline mismatch')
        p = PROTOCOL
        audit, scale, sections = [], [], []
        for row in before['audit']:
            result = self.solver.audit(ScaleEntry(**row['entry']))
            audit.append(dict(row, candidate=result, passed=result['accepted']==row['expected']))
        for row in before['scale']:
            entry = ScaleEntry(**row['entry'])
            result = self.solver.scale(entry)
            error = cents(result['hz'],row['reference_hz'])
            passed = (error<p['cents_limit'] and abs(result['mass_kg_m']-entry.weighed_kg_m)<p['mass_limit']
                      and (error<row['error_cents'] if entry.key<40 else result==row['uniform']))
            scale.append(dict(row,candidate=result,after_cents=error,
                              reduction_cents=row['error_cents']-error,passed=passed))
        for row in before['sections']:
            result = self.solver.section(row['start_sixteenths'])
            ref = row['reference']
            discrepancy = errors(result,ref)
            delta = {k:row['errors'][k]-v for k,v in discrepancy.items()}
            passed = (max(discrepancy.values())<p['response_limit'] and min(delta.values())>0
                      and abs(result['tension_n']/ref['tension_n']-1)<p['tension_limit']
                      and abs(result['total_kg']-ref['total_kg'])<p['mass_limit']
                      and float(np.max(result['max_join_gaps']))<p['join_limit'])
            sections.append(dict(row,candidate=result,after=discrepancy,reduction=delta,passed=passed))
        left, center, right = [s['candidate']['bridge_n'] for s in sections]
        mirror = relative(left,right)
        change = min(relative(left,center),relative(right,center))
        def passed(rows):
            return all(r['passed'] for r in rows)
        verdicts = dict(P82a=passed(audit) and any(r['accepted']!=r['expected'] for r in audit),
                        synthetic_P78a=passed(scale),
                        synthetic_P79a=passed(sections) and mirror<p['mirror_limit'] and change>p['minimum_change'])
        return dict(before, audit=audit, scale=scale, sections=sections,
                    mirror_relative=mirror, center_change_relative=change,
                    verdicts={k:'verified' if v else 'refuted' for k,v in verdicts.items()},
                    baseline_sha256=sha256(raw).hexdigest(), trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    solver=type(self.solver).__qualname__)


class PianoWireTrialConfig(PianoWireConfig):
    def get_wire_solver_class(self):
        return PianoWireSolver

    def get_wire_trial_class(self):
        return PianoWireTrial

    def configure(self):
        super().configure()
        self.register(PianoWireSolver,self.get_wire_solver_class(),singleton=True)
        self.register(PianoWireTrial,self.get_wire_trial_class(),singleton=True)
