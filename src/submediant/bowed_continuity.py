"""Opt-in continuous string vibration with explicit entry portamento.

This is an empirical carrier/drive model, not a physical energy-conservation law.
Different physical strings retain independent phase and normal crossing overlaps.
"""
from dataclasses import dataclass,field
import numpy as np
from .audio_component import ComponentState,DeviceAudio
from .component_model import integer,number,identity,RATE
from .bowed_dsp import HarmonicStringSource,HarmonicSourceFactory,bowed_frequencies,excitation_spans,phase_span
from .bowed_performance import Excitation,BowStyle,PerformedBowedNote
from .equipment_studio import EquipmentStudioConfig

@dataclass(frozen=True)
class ContinuousBowedOptions:
    portamento_frames: int=1200
    coefficient_morph_frames: int=480
    glide_fraction: float=.45
    def __post_init__(self):
        integer(self.portamento_frames,0,4800,'portamento frames')
        integer(self.coefficient_morph_frames,1,4800,'coefficient morph frames')
        number(self.glide_fraction,.01,.5,'maximum note glide fraction')

@dataclass
class ContinuousHarmonicState(ComponentState):
    notes: tuple[PerformedBowedNote,...]
    phase: float=0.
    frequency: float=0.
    previous: PerformedBowedNote|None=None
    last_frame: int=-1
    coefficients: np.ndarray=field(default_factory=lambda:np.zeros(65))
    origin: np.ndarray=field(default_factory=lambda:np.zeros(65))
    transition_start: int=0
    morph_frames: int=0
    glide_frames: int=0
    glide_log_ratio: float=0.
    def close(self):
        self.notes=();self.previous=None;self.coefficients=np.empty(0);self.origin=np.empty(0)


def smoothstep(values):
    u=np.clip(values,0,1)
    return u*u*(3-2*u)

class ContinuousHarmonicSource(HarmonicStringSource):
    def __init__(self,definition,string,options: ContinuousBowedOptions):
        super().__init__(definition,string);self.options=options
    def block_state(self,notes,frames):return ContinuousHarmonicState(self.selected(notes))
    def process_block(self,notes,inputs,block,state):
        out=np.zeros(block.frames);options=self.options
        for span in self.excitation_spans(state.notes,block):
            note=span.note;frames=span.frames;arco=note.bow.excitation is Excitation.ARCO
            target,_=bowed_frequencies(span,self.string)
            fresh=state.previous is None or state.previous.id!=note.id
            if fresh:
                previous=state.previous
                linked=bool(arco and previous is not None and previous.bow.excitation is Excitation.ARCO and note.linked_from==previous.id and state.last_frame+1==note.start_frame)
                state.origin=state.coefficients.copy() if linked else np.zeros(65)
                state.morph_frames=options.coefficient_morph_frames if linked else 0
                state.transition_start=note.start_frame
                # Détaché retains its pitch articulation; slurs explicitly select
                # portamento into the incoming authored bend/vibrato trajectory.
                glide=linked and note.bow.style is BowStyle.SLUR and previous.bow.style is BowStyle.SLUR
                state.glide_frames=min(options.portamento_frames,max(1,int(note.duration_frames*options.glide_fraction))) if glide else 0
                state.glide_log_ratio=float(np.log2(state.frequency/target[0])) if state.glide_frames else 0.
                state.previous=note
            frequency=target
            if state.glide_frames:
                u=smoothstep((frames-state.transition_start)/state.glide_frames)
                frequency=target*2**(state.glide_log_ratio*(1-u))
                # The first new sample advances the existing phase at exactly the
                # last actual frequency, including an unfinished prior glide.
                if fresh:frequency[0]=state.frequency
            phase,state.phase=phase_span(frequency,state.phase)
            h,w=self.weights(note);bank=np.zeros(65);bank[h.astype(int)-1]=w
            blend=smoothstep((frames-state.transition_start)/state.morph_frames) if state.morph_frames else np.ones(len(frames))
            amplitude=span.envelope*note.velocity**.85*.20
            current=np.zeros(65);wave=np.zeros(len(frames))
            for i in np.flatnonzero((bank!=0)|(state.origin!=0)):
                harmonic=i+1
                tilt=10**(np.clip(span.color,-12,12)*np.log2(harmonic)/80)
                decay=1 if arco else np.exp(-span.t*(harmonic-1)*.45)
                desired=bank[i]*tilt*decay*amplitude
                coefficient=state.origin[i]*(1-blend)+desired*blend
                # Keep raw coefficients in state. Applying this mask to stored
                # coefficients too would attenuate them again at each handoff.
                mask=smoothstep((.49*RATE-frequency*harmonic)/(.07*RATE))
                wave+=coefficient*mask*np.sin(2*np.pi*harmonic*phase-.22*np.sqrt(harmonic))
                current[i]=coefficient[-1]
            out[span.indices]+=wave
            state.coefficients=current;state.frequency=float(frequency[-1]);state.last_frame=int(frames[-1])
        return DeviceAudio({'out':out},{})

class ContinuousHarmonicSourceFactory(HarmonicSourceFactory):
    def __init__(self,options: ContinuousBowedOptions):self.options=options
    @property
    def implementation_id(self):return 'submediant.continuous-bowed-harmonics-v1:'+identity(self.options)
    def create(self,definition,string):return ContinuousHarmonicSource(definition,string,self.options)

class ContinuousBowedConfig(EquipmentStudioConfig):
    """Reusable opt-in studio policy; existing baseline studios stay unchanged.

    Compose opt-in continuous string vibration with explicit entry portamento.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_continuous_bowed_options()``: ``ContinuousBowedOptions()``.
        * ``get_bowed_harmonic_factory_class()``: ``ContinuousHarmonicSourceFactory``."""
    def get_continuous_bowed_options(self):return ContinuousBowedOptions()
    def get_bowed_harmonic_factory_class(self):return ContinuousHarmonicSourceFactory
    def configure(self):
        super().configure()
        self.register_instance(ContinuousBowedOptions,self.get_continuous_bowed_options())
