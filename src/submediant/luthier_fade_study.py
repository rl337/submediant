"""CORE05. Repeat W01 over absolute transition positions on the same endpoints."""
from dataclasses import asdict, replace
from hashlib import sha256

from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsModel
from .luthier_fault_study import AbruptSwitch, FaultEndpoints, PROTOCOL as W01, digest
from .luthier_strings import InstrumentCondition
from .performance_model import Note


PROTOCOL = dict(id='CORE05-v1', original=W01, epochs=[601,2401], phase_bins=16,
                absolute_limit_fs=.0001,
                hypothesis='A 480-frame cosine holds switch contribution at or below '
                '0.0001 full scale in every phase, with monotone bounded exact endpoints. '
                'Each string and domain has a lower worst case than the abrupt control.',
                metric='max absolute incremental weight times simultaneous endpoint difference, FS',
                scope='W01 endpoints. Engineering bound of -80 dBFS, no audibility inference.')


def phases(pitch):
    period = RATE/(440*2**((pitch-69)/12))
    count = PROTOCOL['phase_bins']
    return [epoch+round(period*i/count) for epoch in PROTOCOL['epochs'] for i in range(count)]


def score(switch, difference, starts):
    ticks = np.arange(len(difference))
    rows = []
    for start in starts:
        span = W01['transition_frames']
        weights = switch.weights(ticks,start,span)
        require(weights.shape==difference.shape and np.isfinite(weights).all(), 'Invalid weights')
        slope = np.diff(weights,prepend=0.)
        peak = float(np.max(abs(slope*difference)))
        valid = bool(np.all(slope>=0) and np.all(weights[:start]==0)
                     and np.all(weights[start+span:]==1))
        rows.append(dict(start=start, step_fs=peak, valid=valid))
    return rows


class FadeMeasurement:
    def __init__(self, endpoints: FaultEndpoints):
        self.endpoints = endpoints

    def measure(self, switch):
        rows = []
        model = GuitarPhysicsModel()
        for seed,string in zip(W01['seeds'],W01['strings'],strict=True):
            pitch = model.tuning[string-1]
            note = Note('probe',0,W01['duration'],pitch,W01['velocity'],f'string-{string}')
            def response(condition):
                bank = self.endpoints.bank(model,condition)
                return bank.process((note,),{},W01['frames']).outputs['out']
            mint = InstrumentCondition(seed=seed)
            a = response(mint)
            require(np.array_equal(a,response(InstrumentCondition())), 'Seed changed mint state')
            for domain in W01['domains']:
                condition = replace(mint,**{domain:W01['severity']})
                b = response(condition)
                require(np.any(a!=b) and np.array_equal(b,response(condition)), 'Invalid condition replay')
                rows.append(dict(string=string, domain=domain, condition=asdict(condition),
                                 mint_sha256=digest(a),target_sha256=digest(b),
                                 positions=score(switch,b-a,phases(pitch))))
        return rows

    def baseline(self):
        return dict(protocol=PROTOCOL, cases=self.measure(AbruptSwitch()),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class FadeStudyConfig:
    def get_fade_measurement_class(self): return FadeMeasurement

    def get_fade_trial_class(self):
        from .luthier_fade_trial import FadeTrial
        return FadeTrial

    def configure_fade(self):
        from .luthier_fade_trial import FadeTrial
        self.register(FadeMeasurement, self.get_fade_measurement_class(), singleton=True)
        self.register(FadeTrial, self.get_fade_trial_class(), singleton=True)
