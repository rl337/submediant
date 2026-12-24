"""Scheduled transitions between two deterministic family guitar conditions."""
from copy import copy
from dataclasses import dataclass, replace
from hashlib import sha256
import json

import numpy as np

from .audio_component import DeviceAudio
from .component_model import RATE, identity, integer, require
from .equipment_dsp import GuitarFactory
from .guitar_candidate import GuitarCandidateOptions, GuitarPhysicsCompiler, GuitarPhysicsModel
from .luthier_family_config import FamilyCandidateConfig
from .luthier_fault_study import FaultMeasurement, PROTOCOL
from .luthier_strings import (FamilyGuitarBank, FamilyGuitarFactory, GuitarBridge,
                              HardwareModes, InstrumentCondition)
from .string_handling import StringHandlingRenderer


@dataclass(frozen=True)
class FaultChange:
    target: InstrumentCondition
    start: int
    duration: int = RATE//50

    def __post_init__(self):
        require(type(self.target) is InstrumentCondition,'Expected a target condition')
        integer(self.start,0,12*RATE-1,'fault start')
        integer(self.duration,2,12*RATE-self.start,'fault duration')


class SmoothSwitch:
    implementation_id = 'submediant.fault-cosine-v1'

    def weights(self, frames, start, duration):
        phase = np.clip((frames-start)/duration,0.,1.)
        return .5-.5*np.cos(np.pi*phase)


class FaultBank(FamilyGuitarBank):
    """Keep both endpoint histories coherent through the electrical filter."""
    implementation_id = 'submediant.fault-bank-v1'

    def __init__(self, source, target, change, switch):
        super().__init__(source.model,source.compiler,source.options,source.hardware,source.bridge)
        self.target,self.change,self.switch = target,change,switch

    def block_state(self, notes, frames):
        state = super().block_state(notes,frames)
        try:
            state['target'] = self.target.block_state(notes,frames)
            work = sum(length*len(modes) for bank in (state,state['target'])
                       for _,modes,length in bank['entries'])
            require(work <= self.options.max_work,'Combined fault bank work exceeded')
            return state
        except BaseException:
            self.release_block_state(state)
            raise

    def release_block_state(self, state):
        if 'target' in state:
            self.target.release_block_state(state.pop('target'))
        super().release_block_state(state)

    def window(self, state, first, last):
        change = self.change
        if last <= change.start:
            return super().window(state,first,last)
        b = self.target.window(state['target'],first,last)
        if first >= change.start+change.duration:
            return b
        a = super().window(state,first,last)
        weights = self.switch.weights(np.arange(first,last),change.start,change.duration)
        return DeviceAudio({'out':a.outputs['out']*(1-weights)+b.outputs['out']*weights},{})


class FaultFactory(FamilyGuitarFactory):
    implementation_id = 'submediant.fault-factory-v1'

    def __init__(self, native: GuitarFactory, compiler: GuitarPhysicsCompiler,
                 options: GuitarCandidateOptions, handling: StringHandlingRenderer,
                 pickup: HardwareModes, bridge: GuitarBridge, change: FaultChange, switch: SmoothSwitch):
        super().__init__(native,compiler,options,handling,pickup,bridge)
        self.change,self.switch = change,switch

    def create(self, model):
        source = super().create(model)
        if not isinstance(model,GuitarPhysicsModel) or self.change.target == self.bridge.design.condition:
            return source
        hardware,bridge = copy(self.hardware),copy(self.bridge)
        hardware.design = bridge.design = replace(self.bridge.design,condition=self.change.target)
        target = FamilyGuitarBank(model,self.compiler,self.options,hardware,bridge)
        return FaultBank(source,target,self.change,self.switch)

    def implementation_identity(self, model):
        base = super().implementation_identity(model)
        if not isinstance(model,GuitarPhysicsModel):
            return base
        return (*base,FaultBank.implementation_id,self.switch.implementation_id,identity(self.change))


class FaultCandidateConfig(FamilyCandidateConfig):
    def get_guitar_candidate_factory_class(self): return FaultFactory
    def get_fault_change(self): return FaultChange(self.get_guitar_assembly().condition,0)
    def get_fault_switch_class(self): return SmoothSwitch

    def configure(self):
        super().configure()
        self.register_instance(FaultChange,self.get_fault_change())
        self.register(SmoothSwitch,self.get_fault_switch_class(),singleton=True)


class FaultTrial:
    def __init__(self, measurement: FaultMeasurement, switch: SmoothSwitch):
        self.measurement,self.switch = measurement,switch

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(),'Inconclusive. Fault replay mismatch')
        after = self.measurement.measure(self.switch)
        rows = []
        for old,new in zip(before['cases'],after['cases'],strict=True):
            require(all(old[k] == new[k] for k in ('condition','string','mint_sha256','target_sha256'))
                    and old['step_fs'] > 0,'Inconclusive. Changed or silent endpoints')
            ratio = new['step_fs']/old['step_fs']
            passed = new['replay'] and new['monotone'] and new['endpoints'] and ratio <= PROTOCOL['max_ratio']
            rows.append(dict(before=old,after=new,reduction=1-ratio,passed=passed))
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),cases=rows,
                    implementation=after['implementation'],
                    verdict='verified' if all(row['passed'] for row in rows) else 'refuted')
