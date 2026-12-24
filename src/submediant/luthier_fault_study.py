"""L2-W01. Compare switches between existing static PMS-inspired guitar conditions."""
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import RATE, identity, require
from .guitar_candidate import GuitarCandidateOptions, GuitarPhysicsCompiler, GuitarPhysicsModel
from .luthier_strings import (FamilyGuitarBank, GuitarAssembly, GuitarBridge, HardwareModes,
                              InstrumentCondition, SaddlePickup)
from .luthier_bridge import BridgeAssembler, BridgeSolver
from .performance_model import Note


PROTOCOL = dict(
    id='L2-W01-v1', rate_hz=RATE, frames=6144, duration=3600, velocity=.45,
    seeds=[17,41], domains=['tuning','loss','exciter','noise','structure'],
    strings=[1,4], severity=.8, start=601, transition_frames=480,
    hypothesis='Reduce peak switch-induced step by 90% in every single-domain trial.',
    max_ratio=.1, exact_endpoints=True, exact_replay=True, exact_mint=True,
    metric='Peak absolute change in mix weight times simultaneous endpoint difference, FS.',
    scope='Abrupt splice between two existing static pickup renders versus scheduled switch. '
          'Does not establish perceptual transparency or continuous mechanical evolution.')


class FaultEndpoints:
    """Construct independent native banks with common injected physics services."""
    def __init__(self, compiler: GuitarPhysicsCompiler, pickup: SaddlePickup,
                 assembler: BridgeAssembler, solver: BridgeSolver, design: GuitarAssembly,
                 options: GuitarCandidateOptions):
        self.compiler,self.pickup,self.assembler = compiler,pickup,assembler
        self.solver,self.design,self.options = solver,design,options

    def bank(self, model, condition):
        design = replace(self.design,condition=condition)
        return FamilyGuitarBank(model,self.compiler,self.options,HardwareModes(self.pickup,design),
                                GuitarBridge(self.assembler,self.solver,design))


class AbruptSwitch:
    """Measurement control. The incumbent supports only static conditions."""
    implementation_id = 'submediant.static-splice-v1'

    def weights(self, frames, start, duration):
        return (frames >= start).astype(float)


def digest(x):
    return sha256(x.astype('<f8').tobytes()).hexdigest()


def measure(switch, a, b):
    p = PROTOCOL
    start,span = p['start'],p['transition_frames']
    weights = switch.weights(np.arange(len(a)),start,span)
    require(weights.shape == a.shape and np.isfinite(weights).all()
            and np.all((weights>=0)&(weights<=1)), 'Invalid fault transition')
    result = a*(1-weights)+b*weights
    stop = start+span
    return dict(step_fs=float(np.max(abs(np.diff(weights,prepend=0.)*(b-a)))),
                endpoints=bool(np.array_equal(result[:start],a[:start])
                               and np.array_equal(result[stop:],b[stop:])),
                monotone=bool(np.all(np.diff(weights)>=0)),output_sha256=digest(result))


class FaultMeasurement:
    def __init__(self, endpoints: FaultEndpoints):
        self.endpoints = endpoints

    def measure(self, switch):
        p = PROTOCOL
        model = GuitarPhysicsModel()
        rows = []
        for seed,string in zip(p['seeds'],p['strings'],strict=True):
            note = Note('probe',0,p['duration'],model.tuning[string-1],p['velocity'],f'string-{string}')
            def render(condition):
                bank = self.endpoints.bank(model,condition)
                return bank.process((note,),{},p['frames']).outputs['out']
            mint = InstrumentCondition(seed=seed)
            a = render(mint)
            require(np.array_equal(a,render(InstrumentCondition())), 'Seed changed mint output')
            for domain in p['domains']:
                condition = replace(mint,**{domain:p['severity']})
                b = render(condition)
                require(np.any(a!=b), 'Inactive fault domain')
                rows.append(dict(condition=asdict(condition),domain=domain,string=string,
                                 mint_sha256=digest(a),target_sha256=digest(b),
                                 replay=bool(np.array_equal(b,render(condition))),**measure(switch,a,b)))
        return dict(protocol=p,cases=rows,implementation=switch.implementation_id,
                    inputs=identity((model,self.endpoints.design,self.endpoints.options,
                                     FamilyGuitarBank.implementation_id,self.endpoints.assembler.implementation_id,
                                     self.endpoints.solver.implementation_id,self.endpoints.pickup.implementation_id)),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())

    def baseline(self):
        return self.measure(AbruptSwitch())
