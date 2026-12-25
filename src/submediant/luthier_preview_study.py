"""CORE01. Overlapping force impulses on the native reciprocal bridge."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import RATE
from .luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, Soundboard


CENTERS = (110.,440.)
COUNT = 6


def transfer_state(mass, old, new, state):
    full = old @ state.reshape(2,-1).T
    mapped = new.T @ mass @ full
    delta = full - new @ mapped
    return mapped.T.ravel(), float(np.sqrt(np.sum(delta[:,1]*(mass@delta[:,1]))))


def run(solver, system, bases, first, change):
    state = np.zeros(2*bases[0].shape[1])
    pressure = []
    jump = 0.
    for j, basis in enumerate(bases):
        if j:
            state,jump = transfer_state(system.mass,bases[0],basis,state)
        reduced = solver.project(system,basis)
        step = solver.compile(reduced)
        port = 2*(first if not j else 1-first)
        force = np.zeros(4)
        force[port] = .02 if j else 1.
        for i in range(change if not j else RATE//5):
            state = step.advance(state,force)
            force[port] = 0.
            if j:
                pressure.append(state[len(basis.T):] @ reduced.ports[:,2*first])
    return np.array(pressure),jump


def score(trace, target, first):
    hz = np.fft.rfftfreq(len(target),1/RATE)
    def band(x):
        return np.fft.rfft(np.hanning(len(x))*x)[abs(hz-CENTERS[1-first])<=20]
    return dict(trace_error=float(np.linalg.norm(trace-target)/np.linalg.norm(target)),
                quiet_error=float(np.linalg.norm(band(trace-target))/np.linalg.norm(band(target))))


class PreviewMeasurement:
    def __init__(self, solver: BridgeSolver, assembler: BridgeAssembler):
        self.solver,self.assembler = solver,assembler

    def system(self):
        return self.assembler.assemble(Soundboard(),(BridgeString(110.,.25),BridgeString(440.,.75)))

    def cases(self):
        system = self.system()
        full = self.solver.basis(system,CENTERS,len(system.mass))
        for first in (0,1):
            for switch in (601,1201,1801):
                target,_ = run(self.solver,system,[full,full],first,switch)
                yield first,switch,target

    def baseline(self):
        system = self.system()
        local = [self.solver.basis(system,[f],COUNT) for f in CENTERS]
        rows = []
        for first,switch,target in self.cases():
            trace,jump = run(self.solver,system,[local[first],local[1-first]],first,switch)
            rows.append(dict(first=first,switch=switch,jump=jump,**score(trace,target,first),
                             target_sha256=sha256(target.astype('<f8').tobytes()).hexdigest()))
        return dict(study='CORE01-v1',cases=rows, centers_hz=list(CENTERS), budget=COUNT, rate=RATE,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    rule='Shared basis reduces median trace and quiet-band relative L2 vs local pruning. '
                    'At every switch require velocity projection jump <1e-12 in mass norm and '
                    'less than the corresponding local projection loss. No production accuracy claim.')
