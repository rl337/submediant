"""Opt-in Submediant equipment paths for local contact and capture studies.

PMS inspired friction memory, FrankenSim shared support loading, DustyTable
the separate contact clock and Pajupilli performance-conditioned room choice.
See the source links and limits in docs/inspiration/luthier2-experiments.md.
"""
from dataclasses import dataclass, replace
import math
import numpy as np

from .audio_component import DeviceAudio
from .bowed_dsp import BowContactNoise, ContactNoiseFactory, ContactState
from .bowed_performance import Excitation
from .component_model import RATE, identity, number, require
from .equipment_studio import EquipmentStudioConfig
from .instrument_playback import CandidatePlaybackOptions
from .luthier_contact import HammerContact
from .luthier_family_config import FamilyBindings
from .luthier_cedar import BridgeCedarFactory
from .piano_equipment import PianoAudio, PianoFactory
from .room_acoustics import RoomAcoustics
from .room_capture import RoomCaptureCompiler, RoomCaptureConfig, RoomScene


class ContactPiano(PianoAudio):
    implementation_id = 'submediant.contact-piano-v1'

    def __init__(self, definition, options, contact):
        super().__init__(definition, options)
        self.contact = contact

    def _contact_force(self, hammer, hz, velocity, shifted, **parameters):
        return self.contact.force(hammer, hz, velocity, shifted, **parameters)


class ContactPianoFactory(PianoFactory):
    implementation_id = 'submediant.contact-piano-factory-v1'

    def __init__(self, options: CandidatePlaybackOptions, contact: HammerContact):
        super().__init__(options)
        self.contact = contact

    def create(self, definition):
        scale = definition.profile.action.string_scale
        require(scale is None or not scale.reflected_contact, 'Use native piano for reflected strikes')
        return ContactPiano(definition, self.options, self.contact)

    def implementation_identity(self):
        return (*super().implementation_identity(), ContactPiano.implementation_id,
                *self.contact.implementation_identity())


@dataclass(frozen=True)
class BowSurface:
    cooling_s: float = .12
    torsional_admittance: float = .08
    stiffness_n_m: float = 8000.
    heat_gain: float = 6.

    def __post_init__(self):
        number(self.cooling_s,.01,2.,'rosin cooling')
        number(self.torsional_admittance,0,.2,'effective surface admittance')
        number(self.stiffness_n_m,100,20000,'bristle stiffness')
        number(self.heat_gain,0,20,'friction heating')


@dataclass(frozen=True)
class RibbonCompliance:
    local_n_m: float = 2000.
    neighbor_n_m: float = 750.

    def __post_init__(self):
        number(self.local_n_m,1.,1e6,'ribbon support stiffness')
        number(self.neighbor_n_m,0.,1e6,'ribbon transverse stiffness')


class RibbonLoad:
    """Distribute total force among parallel compliant unilateral supports."""
    implementation_id = 'submediant.ribbon-load-v1'

    def stroke_pressure(self, current, active, frames, definition):
        return current

    def _supports(self, total_n, gaps_m, stiffness_n_m):
        number(total_n,0,20,'normal force')
        gaps, k = np.asarray(gaps_m,float), np.asarray(stiffness_n_m,float)
        require(gaps.shape == k.shape and gaps.ndim == 1 and 0 < len(k) <= 32
                and np.isfinite(gaps).all() and np.isfinite(k).all() and min(k)>0,
                'Invalid ribbon supports')
        return gaps, k

    def distribute(self, total_n, gaps_m, stiffness_n_m):
        gaps, k = self._supports(total_n,gaps_m,stiffness_n_m)
        active = np.ones(len(k),dtype=bool)
        while active.any():
            height = (total_n+k[active]@gaps[active])/k[active].sum()
            lifted = active & (height < gaps)
            if not lifted.any():
                return np.maximum(0.,height-gaps)*k
            active[lifted] = False
        return np.zeros_like(k)


@dataclass
class SurfaceState(ContactState):
    temperature: float = 0.
    displacement: float = 0.
    group: tuple = ()

    def close(self):
        super().close()
        self.group = ()
        self.temperature = self.displacement = 0.


class RosinContact:
    """Bristle friction with normalized thermal memory on a prescribed drive."""
    implementation_id = 'submediant.rosin-contact-v1'

    def __init__(self, surface: BowSurface):
        self.surface = surface
        self.cooling = math.exp(-1/(RATE*surface.cooling_s))

    def _response(self, displacement, speed_m_s, limit):
        s = self.surface
        trial = s.stiffness_n_m*(displacement+speed_m_s/RATE)
        force = min(limit,max(-limit,trial/(1+s.stiffness_n_m*s.torsional_admittance/RATE)))
        slip = speed_m_s-s.torsional_admittance*force
        return force, slip-(force/s.stiffness_n_m-displacement)*RATE

    def advance(self, state: SurfaceState, normal_n, speed_m_s):
        s = self.surface
        state.temperature *= self.cooling
        if normal_n <= 0:
            state.displacement = 0.
            return 0.
        limit = normal_n*(.25+.45/(1+state.temperature))
        force, sliding = self._response(state.displacement,speed_m_s,limit)
        state.temperature += s.heat_gain*abs(force*sliding)/RATE
        state.displacement = force/s.stiffness_n_m
        return force


class SurfaceContactNoise(BowContactNoise):
    """Modulate the existing contact channel while preserving its gesture envelope."""
    def __init__(self, definition, string, friction, ribbon):
        super().__init__(definition,string)
        self.friction, self.ribbon = friction, ribbon

    def block_state(self, notes, frames):
        initial = super().block_state(notes,frames)
        return SurfaceState(initial.notes, initial.rng, initial.noise_zi, group=tuple(notes))

    def process_block(self, notes, inputs, block, state):
        dry = super().process_block(notes,inputs,block,state).outputs['out']
        load, speed = np.zeros(block.frames), np.zeros(block.frames)
        for span in self.excitation_spans(state.notes, block):
            note = span.note
            if note.bow.excitation is not Excitation.ARCO:
                continue
            pressure = span.pressure.copy()
            if note.gesture:
                sharing = [n for n in state.group if n.gesture and n.gesture.id == note.gesture.id
                           and n.bow.excitation is Excitation.ARCO]
                # Re-evaluate only when a support enters or leaves the stroke.
                edges = sorted({int(span.frames[0]), int(span.frames[-1])+1,
                                *(t for n in sharing for t in (n.start_frame,n.end_frame)
                                  if span.frames[0] < t <= span.frames[-1])})
                for lo,hi in zip(edges,edges[1:]):
                    active = [n for n in sharing if n.start_frame <= lo < n.end_frame]
                    if len(active)>1 and note in active:
                        stiffness = [1000.+2000.*n.bow.pressure.as_dsp_float() for n in active]
                        weights = self.ribbon.distribute(1.,np.zeros(len(active)),stiffness)
                        section = slice(lo-span.frames[0],hi-span.frames[0])
                        total = self.ribbon.stroke_pressure(pressure[section],active,
                                                            span.frames[section],self.definition)
                        pressure[section] = total*weights[active.index(note)]
            load[span.indices] = pressure
            speed[span.indices] = (.05+.6*note.velocity)*(-1 if note.gesture and note.gesture.direction=='up' else 1)
        for i,(force,velocity) in enumerate(zip(load,speed)):
            friction = self.friction.advance(state,force,velocity)
            dry[i] *= .5+abs(friction)
        return DeviceAudio({'out':dry},{})


class SurfaceContactFactory(ContactNoiseFactory):
    def __init__(self, friction: RosinContact, ribbon: RibbonLoad):
        self.friction, self.ribbon = friction, ribbon

    @property
    def implementation_id(self):
        return 'submediant.bow-surface-v1:'+identity((self.friction.implementation_id,
                                                    self.friction.surface,self.ribbon.implementation_id))

    def create(self, definition, string):
        return SurfaceContactNoise(definition,string,self.friction,self.ribbon)


class FamilyEquipmentConfig(FamilyBindings, EquipmentStudioConfig):
    """Opt in to shared Cedar, midpoint piano and temperature-dependent bow contact."""
    def get_cedar_factory_class(self): return BridgeCedarFactory
    def get_piano_factory_class(self): return ContactPianoFactory
    def get_bowed_contact_factory_class(self): return SurfaceContactFactory
    def get_bow_surface(self): return BowSurface()
    def get_rosin_contact_class(self): return RosinContact
    def get_ribbon_compliance(self): return RibbonCompliance()
    def get_ribbon_load_class(self): return RibbonLoad

    def configure(self):
        super().configure()
        self.register_instance(BowSurface,self.get_bow_surface())
        self.register(RosinContact,self.get_rosin_contact_class(),singleton=True)
        self.register_instance(RibbonCompliance,self.get_ribbon_compliance())
        self.register(RibbonLoad,self.get_ribbon_load_class(),singleton=True)


class PerformanceRoom:
    """Interpolate two authored acoustic treatments by median onset spacing."""
    implementation_id = 'submediant.performance-room-v1'

    def __init__(self, compiler: RoomCaptureCompiler):
        self.compiler = compiler

    def resolve(self, scene: RoomScene, notes, lively: RoomAcoustics):
        dry = scene.acoustics
        require(isinstance(dry,RoomAcoustics) and isinstance(lively,RoomAcoustics)
                and dry.coupled_space == lively.coupled_space, 'Incompatible room treatments')
        onsets = sorted({note.start_frame for note in notes if note.velocity > 0})
        require(len(onsets)>=2, 'Room selection requires two distinct onsets')
        amount = float(np.clip((np.median(np.diff(onsets))/RATE-.1)/.9,0,1))

        def mix(a,b):
            return (1-amount)*a+amount*b

        def bands(a,b):
            return tuple(mix(x,y) for x,y in zip(a,b))

        acoustics = RoomAcoustics(
            tuple(bands(a,b) for a,b in zip(dry.surface_bands,lively.surface_bands)),
            bands(dry.scattering,lively.scattering),mix(dry.occupancy,lively.occupancy),
            bands(dry.audience_absorption_m2,lively.audience_absorption_m2),
            mix(dry.late_gain,lively.late_gain),mix(dry.mode_gain,lively.mode_gain),dry.coupled_space)
        return replace(scene, acoustics=acoustics)

    def compile(self, template, scene, notes, lively):
        return self.compiler.compile(template,self.resolve(scene,notes,lively))


class PerformanceRoomConfig(RoomCaptureConfig):
    def get_performance_room_class(self): return PerformanceRoom

    def configure(self):
        super().configure()
        self.register(PerformanceRoom,self.get_performance_room_class(),singleton=True)
