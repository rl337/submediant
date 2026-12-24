"""Experimental hardware and shared bridge on the existing Cedar signal ports."""
import numpy as np

from .audio_component import DeviceAudio
from .cedar_native import ExpressiveCedarBank, NativeCedar, PhysicalCedarFactory, CedarExecutionOptions
from .component_model import identity, require
from .guitar_candidate import GuitarCandidateOptions, GuitarPhysicsCompiler
from .luthier_strings import GuitarBridge, HardwareModes
from .string_handling import StringHandlingRenderer
from .sympathetic_resonance import SympatheticResonance


class HardwareBank(ExpressiveCedarBank):
    implementation_id = 'submediant.hardware-cedar-bank-v1'

    def __init__(self, model, compiler, options, handling, hardware):
        super().__init__(model,compiler,options,handling)
        self.hardware = hardware

    def block_state(self, notes, frames):
        require(all(not n.bends and not n.slide_from for n in notes),
                'Hardware study requires stationary stops without bends or slides')
        state = super().block_state(notes,frames)
        state['entries'] = self.hardware.resolve(self.model,state['entries'])
        return state


class BridgeCedar(NativeCedar):
    """Retain calibrated observation routes and add a separately computed bridge return."""

    def __init__(self, definition, compiler, options, handling, engine, execution, hardware, bridge):
        super().__init__(definition,compiler,options,handling,engine,execution)
        self.bank = HardwareBank(self.model,compiler,options,handling,hardware)
        self.bridge = bridge

    def block_state(self, notes, frames):
        state = super().block_state(notes,frames)
        try:
            entries = state['state']['source']['entries']
            response = self.bridge.response(self.model,entries,frames)
            state['mechanical'] = np.convolve(response.sum(axis=0),self.kernel)[:frames]*self.gain
            return state
        except BaseException:
            self.release_block_state(state)
            raise

    def process_block(self, notes, inputs, block, state):
        original = super().process_block(notes,inputs,block,state)
        outputs = dict(original.outputs)
        change = state['mechanical'][block.start:block.end]
        outputs['sympathetic'] = outputs['sympathetic']+change
        outputs['out'] = outputs['out']+change
        require(np.max(abs(outputs['out']),initial=0)<1, 'Shared bridge exceeds Cedar headroom')
        return DeviceAudio(outputs,original.internal)


class BridgeCedarFactory(PhysicalCedarFactory):
    implementation_id = 'submediant.bridge-cedar-v1'

    def __init__(self, compiler: GuitarPhysicsCompiler, options: GuitarCandidateOptions,
                 handling: StringHandlingRenderer, engine: SympatheticResonance,
                 execution: CedarExecutionOptions, hardware: HardwareModes, bridge: GuitarBridge):
        super().__init__(compiler,options,handling,engine,execution)
        self.hardware, self.bridge = hardware, bridge

    def implementation_identity(self):
        return (*super().implementation_identity(), HardwareBank.implementation_id,
                self.hardware.implementation_id, self.hardware.pickup.implementation_id,
                self.bridge.implementation_id, self.bridge.assembler.implementation_id,
                self.bridge.solver.implementation_id, identity(self.bridge.design))

    def create(self, definition):
        return BridgeCedar(definition,self.compiler,self.options,self.handling,self.engine,
                           self.execution,self.hardware,self.bridge)
