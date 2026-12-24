"""Opt-in physical guitar candidate. Pajupilli inspired fixed hardware, PMS part wear.

The bridge receives an authored impulse per pluck. Its string fundamentals are
additional mechanical coordinates, separate from the dry magnetic observation.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
import math
import numpy as np

from .component_model import RATE, identity, integer, number, require
from .equipment_dsp import GuitarFactory
from .guitar_candidate import (GuitarPhysicsBank, GuitarCandidateFactory, GuitarCandidateOptions,
                               GuitarPhysicsCompiler, GuitarPhysicsModel, GuitarPickupMode,
                               validate_guitar_notes)
from .luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, Soundboard
from .performance_model import Note
from .string_handling import StringHandlingRenderer


@dataclass(frozen=True)
class InstrumentCondition:
    """Independent dimensionless severities, stable per component and domain."""
    seed: int = 17
    tuning: float = 0.
    loss: float = 0.
    exciter: float = 0.
    noise: float = 0.
    structure: float = 0.

    def __post_init__(self):
        integer(self.seed, 0, 2**32-1, 'condition seed')
        for field in ('tuning','loss','exciter','noise','structure'):
            number(getattr(self,field), 0, 1, field)

    def variation(self, component, domain):
        key = f'luthier-condition-v1/{self.seed}/{component}/{domain}'.encode()
        return int.from_bytes(sha256(key).digest()[:4], 'big')/2**32


@dataclass(frozen=True)
class GuitarAssembly:
    board: Soundboard = Soundboard()
    condition: InstrumentCondition = InstrumentCondition()
    preview_modes: int | None = None
    bridge_gain: float = .02

    def __post_init__(self):
        require(type(self.board) is Soundboard and type(self.condition) is InstrumentCondition,
                'Expected physical board and condition')
        if self.preview_modes is not None:
            integer(self.preview_modes, 1, 19, 'preview modes')
        number(self.bridge_gain, 0, .1, 'bridge gain')


class SaddlePickup:
    implementation_id = 'submediant.saddle-aperture-v1'

    def __init__(self, compiler: GuitarPhysicsCompiler):
        self.compiler = compiler

    def modes(self, model: GuitarPhysicsModel, note: Note, condition: InstrumentCondition):
        validate_guitar_notes(model, (note,), note.end_frame)
        index = int(note.voice.split('-')[1])-1
        fret = note.pitch-model.tuning[index]
        base = self.compiler.string_modes(model,note.pitch,note.voice)
        if (not fret or model.scale is not None) and not (condition.loss or condition.tuning or condition.exciter):
            return base
        scale = 2**(fret/12)
        q, w = model.pickup_fraction*scale, model.pickup_width*scale
        require(q+w/2 <= 1, 'Pickup lies beyond stopped length')
        part = note.voice
        cents = condition.tuning*12*(2*condition.variation(part,'tuning')-1)
        ratio = 2**(cents/1200)
        loss = 1+condition.loss*(.1+.4*condition.variation(part,'loss'))
        softness = condition.exciter*condition.variation(part,'exciter')
        omega0 = 2*math.pi*base[0].frequency_hz*ratio
        p = model.pluck_position(fret)
        result = []
        for mode in base:
            n, hz = mode.harmonic, mode.frequency_hz*ratio
            if hz >= .49*RATE:
                continue
            gamma = mode.gamma*loss
            omega = 2*math.pi*hz
            displacement = 2*math.sin(n*math.pi*p)/(math.pi**2*n*n*p*(1-p))
            pickup = math.sin(n*math.pi*q)*float(np.sinc(n*w/2))
            gain = -displacement*pickup*(omega+gamma**2/omega)/omega0
            gain *= model.output_scale*math.exp(-softness*n*n*.003)
            result.append(GuitarPickupMode(n,hz,gain,gamma,math.ceil(math.log(1000)/gamma*RATE)))
        return tuple(result)


class GuitarBridge:
    """Carry shared coordinates across plucks and instantaneous fret changes."""
    implementation_id = 'submediant.guitar-bridge-v2'

    def __init__(self, assembler: BridgeAssembler, solver: BridgeSolver, design: GuitarAssembly):
        self.assembler, self.solver, self.design = assembler, solver, design

    def response(self, model, entries, frames):
        design = self.design
        require(frames <= 12*RATE and len(entries) <= 128, 'Bridge study budget exceeded')
        values = np.zeros((6,frames))
        if not entries or design.bridge_gain == 0:
            return values
        condition = design.condition
        board = replace(design.board, rib_height_m=design.board.rib_height_m*(1-.25*condition.structure))
        strings = [BridgeString(440*2**((pitch-69)/12), i/5, angle_rad=.12)
                   for i,pitch in enumerate(model.tuning)]
        # Initial conditions cannot depend on future frets. Use open tuning
        # for unplayed coordinates and compile changes at the actual onset.
        changes = {}
        excitation = np.zeros((frames,12))
        for note,modes,_ in entries:
            i = int(note.voice.split('-')[1])-1
            changes.setdefault(note.start_frame,[]).append((i,modes[0]))
            drive = note.velocity*model.output_scale
            excitation[note.start_frame,2*i] += drive
            excitation[note.start_frame,2*i+1] += .1*drive
            if condition.noise:
                rattle = condition.variation(note.voice,'rattle')*condition.noise
                excitation[note.start_frame+7,2*i+1] += drive*rattle

        stop = max(note.start_frame+length for note,_,length in entries)
        starts = sorted(changes)
        step = state = basis = None
        for start,end in zip(starts,starts[1:]+[stop]):
            changed = False
            for i,mode in changes[start]:
                current = replace(strings[i], hz=mode.frequency_hz, loss_per_s=2*mode.gamma)
                changed |= current != strings[i]
                strings[i] = current
            if step is None or changed:
                system = self.assembler.assemble(board,tuple(strings))
                if design.preview_modes:
                    if basis is None:
                        # Include all strings even when only one was plucked.
                        centers = [s.hz for s in strings]
                        basis = self.solver.basis(system,centers,design.preview_modes)
                    system = self.solver.project(system,basis)
                step = self.solver.compile(system)
                observation = system.ports[:,::2].T
                if state is None:
                    state = np.zeros(len(step.transition))
            # Changing stiffness at a fixed displacement performs external work.
            # No state reset, normalization or reinterpretation of stored energy.
            for frame in range(start,end):
                state = step.transition@state+step.drive@excitation[frame]
                values[:,frame] = observation@state[observation.shape[1]:]
        # A future event must never move an earlier release envelope.
        gate = np.zeros(frames)
        for note,_,length in entries:
            if not note.velocity:
                continue
            end = note.start_frame+length
            fade = min(length,model.release_frames)
            gate[note.start_frame:end-fade] = 1.
            gate[end-fade:end] = np.maximum(gate[end-fade:end],np.linspace(1.,0.,fade))
        require(np.isfinite(values).all(), 'Invalid bridge response')
        return values*(gate*design.bridge_gain)


class HardwareModes:
    """Shared per-voice compilation for candidate and equipment banks."""

    implementation_id = 'submediant.hardware-modes-v1'

    def __init__(self, pickup: SaddlePickup, design: GuitarAssembly):
        self.pickup, self.design = pickup, design

    def resolve(self, model, entries):
        result = []
        cache = {}
        for note,_,length in entries:
            key = (note.voice,note.pitch)
            if key not in cache:
                cache[key] = self.pickup.modes(model,note,self.design.condition)
            modes = cache[key]
            result.append((note,modes,min(length,max(m.frames for m in modes))))
        return tuple(result)


class FamilyGuitarBank(GuitarPhysicsBank):
    implementation_id = 'submediant.family-guitar-bank-v1'

    def __init__(self, model, compiler, options, pickup, bridge):
        super().__init__(model,compiler,options)
        self.hardware, self.bridge = pickup, bridge

    def block_state(self, notes, frames):
        state = super().block_state(notes, frames)
        entries = self.hardware.resolve(self.model,state['entries'])
        state['entries'] = entries
        state['bridge'] = self.bridge.response(self.model, entries, frames)
        return state

    def source_window(self, state, first, last):
        dry = super().source_window(state,first,last)
        motion = state['bridge'][:,first:last]
        voice = state.get('drive_voice')
        if voice is not None:
            return dry+motion[int(voice.split('-')[1])-1]
        return dry+motion.sum(axis=0)


class FamilyGuitarFactory(GuitarCandidateFactory):
    implementation_id = 'submediant.family-guitar-v1'

    def __init__(self, native: GuitarFactory, compiler: GuitarPhysicsCompiler,
                 options: GuitarCandidateOptions, handling: StringHandlingRenderer,
                 pickup: HardwareModes, bridge: GuitarBridge):
        super().__init__(native, compiler, options, handling)
        self.hardware, self.bridge = pickup, bridge

    def create(self, model):
        if not isinstance(model, GuitarPhysicsModel):
            return super().create(model)
        require(model.handling is None, 'Handling events need the original guitar bank')
        return FamilyGuitarBank(model,self.compiler,self.options,self.hardware,self.bridge)

    def implementation_identity(self, model):
        if not isinstance(model, GuitarPhysicsModel):
            return super().implementation_identity(model)
        return (self.implementation_id, self.compiler.implementation_for(model), self.hardware.implementation_id,
                self.hardware.pickup.implementation_id,
                self.bridge.implementation_id, self.bridge.assembler.implementation_id,
                self.bridge.solver.implementation_id, FamilyGuitarBank.implementation_id,
                identity(self.bridge.design))
