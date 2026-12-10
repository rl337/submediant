"""Authored deterministic device algorithms, not measured commercial emulations."""
from dataclasses import dataclass
from hashlib import sha256
from typing import Mapping
from .audio_component import AudioComponent,DeviceAudio,InputHistory
from . import equipment_blocks as blocks

import numpy as np

from .component_model import ComponentDefinition,RATE,SignalRef,PortKind,Direction,require
from .guitar_strings import GuitarStringDefinition,GuitarString
from .equipment_model import (GuitarDefinition,StringedInstrumentDefinition,PercussionKitDefinition,DrumKitDefinition,AmplifierDefinition,CabinetDefinition,
                              RoomDefinition,MixerDefinition)
from .combination_splitter import CombinationSplitterDefinition,CombinationSplitterFactory
from .pedal_dsp import PedalFactory
from .pedal_model import PedalDefinition
from .performance_model import Note
from .percussion_events import EVENT_TYPES
from .percussion_factory import PercussionKitFactory


def frequency(pitch): return 440*2**((pitch-69)/12)


def random_for(seed,note_id):
    value=int.from_bytes(sha256(f'{seed}:{note_id}'.encode()).digest()[:8],'little')
    return np.random.default_rng(value)


@dataclass(frozen=True)
class CompositeExecutionPlan:
    component: ComponentDefinition
    children: tuple[tuple[str,AudioComponent],...]
    order: tuple[str,...]
    notes: tuple[Note,...]

    def __post_init__(self):
        require(isinstance(self.component,ComponentDefinition),'Expected typed composite spool definition')
        require(isinstance(self.children,tuple) and all(isinstance(p,tuple) and len(p)==2 and isinstance(p[0],str) and callable(getattr(p[1],'process',None)) for p in self.children),'Invalid composite spool implementations')
        names=tuple(name for name,_ in self.children)
        require(len(set(names))==len(names) and set(names)=={c.id for c in self.component.children},'Composite spool child mismatch')
        require(isinstance(self.order,tuple) and len(set(self.order))==len(self.order) and set(self.order)==set(names),'Invalid composite spool order')
        positions={name:i for i,name in enumerate(self.order)}
        require(all(w.source.child is None or w.target.child is None or positions[w.source.child]<positions[w.target.child] for w in self.component.connections),'Composite spool order violates routing')
        require(isinstance(self.notes,tuple) and all(isinstance(n,(Note,*EVENT_TYPES)) for n in self.notes),'Invalid composite spool notes')


class CompositeAudioComponent(AudioComponent):
    """Execute declared internal cables against already constructed child objects."""
    def __init__(self,definition,children: Mapping[str,AudioComponent]):
        self.component=definition
        require(set(children)=={c.id for c in definition.children},'Composite child implementation mismatch')
        self.children=dict(children)
        pending={c.id:{w.source.child for w in definition.connections
                      if w.target.child==c.id and w.source.child is not None} for c in definition.children}
        order=[]
        while pending:
            ready=sorted(k for k,v in pending.items() if not v)
            require(ready,'Internal component cycle')
            order.extend(ready)
            for k in ready: pending.pop(k)
            for deps in pending.values(): deps.difference_update(ready)
        self.order=tuple(order)

    def validate_events(self,notes):
        if any(p.kind is PortKind.PERFORMANCE for p in self.component.ports):
            from .performance_model import ResolvedPerformanceEvent
            require(isinstance(notes,tuple) and all(isinstance(n,ResolvedPerformanceEvent) for n in notes),'Performance input requires resolved events')

    def spool_plan(self,notes):
        require(getattr(self.process,'__func__',None) is CompositeAudioComponent.process,
                'Custom composite processing needs an explicit spool_plan')
        return CompositeExecutionPlan(self.component,tuple(self.children.items()),self.order,notes)

    def process(self,notes,inputs,frames):
        self.validate_events(notes)
        completed={};signals={}
        def audio_source(endpoint):
            return inputs[endpoint.port] if endpoint.child is None else completed[endpoint.child].outputs[endpoint.port]
        for id_ in self.order:
            child=next(c for c in self.component.children if c.id==id_)
            child_inputs={};child_notes=()
            for connection in self.component.connections:
                if connection.target.child!=id_: continue
                target=child.port(connection.target.port)
                if target.kind in (PortKind.MUSICAL,PortKind.PERFORMANCE):
                    require(connection.source.child is None,'This profile exposes musical events from the containing instrument')
                    child_notes=notes
                else:
                    values=audio_source(connection.source)
                    child_inputs.setdefault(target.id,np.zeros(frames))[:] += values
            result=self.children[id_].process(child_notes,child_inputs,frames)
            expected={p.id for p in child.ports if p.kind is PortKind.AUDIO and p.direction is Direction.OUTPUT}
            require(set(result.outputs)==expected,'Internal component output contract mismatch')
            completed[id_]=result
            for port,values in result.outputs.items():
                signals[SignalRef((self.component.id,id_),port)]=values
            for ref,values in result.internal.items():
                require(ref.path[0]==id_,'Internal observation has wrong component root')
                rebased=SignalRef((self.component.id,*ref.path),ref.port)
                require(rebased not in signals,'Duplicate nested signal identity')
                signals[rebased]=values
        outputs={}
        for connection in self.component.connections:
            if connection.target.child is None:
                outputs.setdefault(connection.target.port,np.zeros(frames))[:] += audio_source(connection.source)
        return DeviceAudio(outputs,signals)


@dataclass(frozen=True)
class StringDSPParameters:
    level: float
    decay_seconds: float
    pluck_strength: float
    pluck_decay_seconds: float
    harmonic_decay_seconds: float
    brightness: float
    octave_up_level: float
    sub_octave_level: float
    fourth_harmonic_level: float
    quarter_frequency_level: float
    slide_level: float
    lift_level: float
    pressure_depth_cents: float
    pressure_settle_ms: float
    pressure_lift_ms: float
    release_frames: int
    lift_frames: int
    open_strings: tuple[tuple[str,int],...]
    seed: int

    @classmethod
    def from_definition(cls,d):
        if isinstance(d,GuitarStringDefinition):
            voicing=d.voicing;strings=(d,)
        else:
            require(isinstance(d,StringedInstrumentDefinition),'Expected typed string or instrument')
            strings=d.strings;voicing=strings[0].voicing
            require(all(s.voicing==voicing for s in strings),'Direct aggregate DSP requires homogeneous strings')
        return cls(*(getattr(voicing,name).as_dsp_float() for name in ('level','decay_seconds','pluck_strength','pluck_decay_seconds',
            'harmonic_decay_seconds','brightness','octave_up_level','sub_octave_level','fourth_harmonic_level',
            'quarter_frequency_level','slide_level','lift_level','pressure_depth_cents','pressure_settle_ms','pressure_lift_ms')),
            voicing.release_frames,voicing.lift_frames,tuple((s.id,s.open_pitch.as_int()) for s in strings),voicing.seed)

    def open_pitch(self,voice):
        pitch=next((pitch for id_,pitch in self.open_strings if id_==voice),None)
        require(pitch is not None,'Musical voice is not provided by this string')
        return pitch


# Existing direct DSP clients may retain this snapshot name.
GuitarDSPParameters=StringDSPParameters



@dataclass(frozen=True)
class FretPressureEnvelope:
    depth_cents: float
    settle_frames: int
    lift_frames: int

    def curve(self,note,offsets,open_pitch,slides_to_next=False):
        if not self.depth_cents or note.pitch==open_pitch: return np.zeros_like(offsets)
        attack=np.zeros_like(offsets) if note.slide_from else .5*(1+np.cos(np.pi*np.clip(offsets/self.settle_frames,0,1)))
        lift=np.zeros_like(offsets)
        if note.finger_lift and not slides_to_next:
            lift=.5*(1-np.cos(np.pi*np.clip((offsets-(note.duration_frames-1-self.lift_frames))/self.lift_frames,0,1)))
        # Union of two eased contacts: short notes cannot double the flat offset.
        return -self.depth_cents/100*(attack+lift-attack*lift)



class StringGenerators(AudioComponent):
    process_block=blocks.strings
    def process(self,notes,inputs,frames): return DeviceAudio({'out':self.render(notes,frames)},{})

    def __init__(self,definition: GuitarStringDefinition | StringedInstrumentDefinition):
        self.definition=StringDSPParameters.from_definition(definition)
        d=self.definition
        self.pressure=FretPressureEnvelope(d.pressure_depth_cents,round(d.pressure_settle_ms*RATE/1000),round(d.pressure_lift_ms*RATE/1000))

    def render(self,notes: tuple[Note,...],frames):
        d=self.definition;output=np.zeros(frames);states={}
        for note in notes:
            count=note.duration_frames
            offsets=np.arange(count,dtype=np.float64)
            bends=np.interp(offsets,[0,*[p.offset_frames for p in note.bends]],
                [0,*[p.semitones for p in note.bends]]) if note.bends else np.zeros(count)
            pitches=note.pitch+bends
            previous=states.get(note.voice)
            following=next((n for n in notes if n.voice==note.voice and n.start_frame>=note.end_frame),None)
            slides_to_next=following is not None and following.slide_from==note.id
            pitches+=self.pressure.curve(note,offsets,d.open_pitch(note.voice),slides_to_next)
            if note.slide_from is not None:
                glide=min(count,960)
                pitches[:glide]=np.linspace(previous[1],pitches[glide-1],glide)
            hz=frequency(pitches)
            phase_start=previous[0] if note.slide_from is not None else 0.
            phases=phase_start+2*np.pi*np.concatenate(([0.],np.cumsum(hz[:-1])))/RATE
            phase_end=phase_start+2*np.pi*hz.sum()/RATE
            attack=np.minimum(1,(offsets+1)/100) if note.slide_from is None else np.ones(count)
            age_start=previous[3] if note.slide_from is not None else 0
            excitation_age=age_start+offsets
            # Layer the requested twice/half frequencies alongside a bright third partial.
            def waveform(ph,instant_hz,age):
                result=np.zeros_like(ph)
                if not ph.size: return result
                for ratio,level in ((1,1),(2,d.octave_up_level),(.5,d.sub_octave_level),
                                    (3,d.brightness*.12),(4,d.fourth_harmonic_level),(.25,d.quarter_frequency_level)):
                    if level==0: continue
                    # Smoothly remove partials between 90% and 98% of Nyquist.
                    taper=np.clip((.98*RATE/2-np.asarray(instant_hz)*ratio)/(.08*RATE/2),0,1)
                    damping=np.exp(-max(0,ratio-1)*age/(RATE*d.harmonic_decay_seconds)) if d.harmonic_decay_seconds else 1
                    result+=level*np.sin(ph*ratio)*taper*damping
                return result
            def pluck(age): return 1-d.pluck_strength+d.pluck_strength*np.exp(-age/(RATE*d.pluck_decay_seconds))
            envelope=d.level*note.velocity*attack*np.exp(-offsets/(RATE*d.decay_seconds))*pluck(excitation_age)
            if note.slide_from is not None:
                envelope=previous[2]*np.exp(-offsets/(RATE*d.decay_seconds))*pluck(excitation_age)/pluck(age_start)
            output[note.start_frame:note.end_frame]+=waveform(phases,hz,excitation_age)*envelope
            end_level=float(envelope[-1])
            states[note.voice]=(phase_end,float(pitches[-1]),end_level,age_start+count)
            # Ring/release ends when this voice is played again; a slide continues its state.
            following=next((n for n in notes if n.voice==note.voice and n.start_frame>=note.end_frame),None)
            if following is None or following.slide_from!=note.id:
                end=min(frames,note.end_frame+d.release_frames,following.start_frame if following else frames)
                tail=np.arange(end-note.end_frame)
                phase=phase_end+2*np.pi*frequency(pitches[-1])*tail/RATE
                release=np.exp(-6*tail/d.release_frames)*(1-tail/d.release_frames)
                output[note.end_frame:end]+=waveform(phase,frequency(pitches[-1]),age_start+count+tail)*end_level*release
        return output


class StringSlide(AudioComponent):
    process_block=blocks.slide
    def process(self,notes,inputs,frames):
        output,squeak=self.render(notes,inputs['in'])
        return DeviceAudio({'out':output,'squeak':squeak},{})

    def __init__(self,definition: GuitarStringDefinition | StringedInstrumentDefinition): self.definition=StringDSPParameters.from_definition(definition)

    def render(self,notes,strings):
        d=self.definition;squeak=np.zeros(len(strings));by_id={n.id:n for n in notes}
        for note in notes:
            if note.slide_from is None: continue
            source=by_id[note.slide_from];size=min(2400,len(strings)-note.start_frame)
            t=np.arange(size)/RATE;delta=abs(note.pitch-source.pitch)
            rng=random_for(d.seed,note.id)
            noise=rng.uniform(-1,1,size)
            noise=np.concatenate(([0.],np.diff(noise)))
            carrier=np.sin(2*np.pi*(1500*t+2400*t*t))
            envelope=np.sin(np.linspace(0,np.pi,size))**2*np.exp(-18*t)
            squeak[note.start_frame:note.start_frame+size]+=d.level*d.slide_level*note.velocity*min(delta/4,1)*envelope*(.6*carrier+.4*noise)
        return strings+squeak,squeak


class FingerLiftResonance(AudioComponent):
    process_block=blocks.lift
    def process(self,notes,inputs,frames):
        output,residual=self.render(notes,inputs['in'])
        return DeviceAudio({'out':output,'residual':residual},{})

    def __init__(self,definition: GuitarStringDefinition | StringedInstrumentDefinition): self.definition=StringDSPParameters.from_definition(definition)

    def render(self,notes,waveform):
        d=self.definition;residual=np.zeros(len(waveform))
        for note in notes:
            following=next((n for n in notes if n.voice==note.voice and n.start_frame>=note.end_frame),None)
            open_pitch=d.open_pitch(note.voice)
            if not note.finger_lift or note.pitch==open_pitch or following is not None and following.slide_from==note.id: continue
            end=min(len(waveform),note.end_frame+d.lift_frames,following.start_frame if following else len(waveform))
            size=end-note.end_frame
            if size<=0: continue
            t=np.arange(size)/RATE
            envelope=(1-np.exp(-t*1500))*np.exp(-t*RATE*7/d.lift_frames)
            residual[note.end_frame:end]+=d.level*d.lift_level*note.velocity*np.sin(2*np.pi*frequency(open_pitch)*t)*envelope
        return waveform+residual,residual


class SynthesizedGuitarString(CompositeAudioComponent,GuitarString):
    def __init__(self,definition: GuitarStringDefinition,component: ComponentDefinition):
        require(component.id==definition.id,'String definition/component identity mismatch')
        component.validate_instrument()
        self.voice=definition.id
        super().__init__(component,{'generator':StringGenerators(definition),
            'slide':StringSlide(definition),'lift':FingerLiftResonance(definition)})
    def spool_plan(self,notes):
        require(getattr(self.process,'__func__',None) is SynthesizedGuitarString.process,
                'Custom string processing needs an explicit spool_plan')
        return CompositeExecutionPlan(self.component,tuple(self.children.items()),self.order,
                                      tuple(n for n in notes if n.voice==self.voice))
    def process(self,notes,inputs,frames):
        return super().process(tuple(n for n in notes if n.voice==self.voice),inputs,frames)


# Compatibility name for the original concrete runtime class.
StringVoice=SynthesizedGuitarString


class GuitarStringFactory:
    implementation_id='submediant.synthesized-plucked-string-v5'
    def create(self,definition: GuitarStringDefinition,component: ComponentDefinition):
        return SynthesizedGuitarString(definition,component)


class StringBank(CompositeAudioComponent):
    def __init__(self,definition,strings: GuitarStringFactory):
        bank=next(c for c in definition.component.children if c.id=='strings')
        super().__init__(bank,{**{s.id:strings.create(s,definition.string_component(i)) for i,s in enumerate(definition.strings)},'sum':SumAudio()})


class PickupTone(AudioComponent):
    process_block=blocks.pickup
    def input_history(self): return (InputHistory('in',0 if self.tone==10 else 63),)
    def __init__(self,volume,tone,neck):
        self.gain=volume.as_dsp_float()/10;self.tone=tone.as_dsp_float();self.neck=neck
    def process(self,notes,inputs,frames):
        source=inputs['in']
        if self.tone==10: result=source
        else:
            alpha=(.05 if self.neck else .12)+.08*self.tone
            kernel=alpha*(1-alpha)**np.arange(64)
            result=np.convolve(source,kernel)[:frames]
        return DeviceAudio({'out':result*self.gain},{})


class GuitarInstrument(CompositeAudioComponent):
    def __init__(self,definition,strings: GuitarStringFactory):
        children={'strings':StringBank(definition,strings),'neck':PickupTone(definition.neck_volume,definition.neck_tone,True)}
        if definition.pickup_count==2:
            children.update(bridge=PickupTone(definition.bridge_volume,definition.bridge_tone,False),sum=SumAudio())
        super().__init__(definition.component,children)


class GuitarFactory:
    implementation_id='submediant.stringed-instrument-v5'
    def __init__(self,strings: GuitarStringFactory): self.strings=strings
    def create(self,definition: StringedInstrumentDefinition): return GuitarInstrument(definition,self.strings)


class DrumGenerator(AudioComponent):
    process_block=blocks.pocket
    def process(self,notes,inputs,frames): return DeviceAudio({'out':self.render(notes,frames)},{})

    def __init__(self,definition,voice): self.definition,self.voice=definition,voice

    def render(self,notes,frames):
        d,v=self.definition,self.voice;output=np.zeros(frames)
        for note in notes:
            if note.pitch!=v.note.as_int(): continue
            size=min(frames-note.start_frame,note.duration_frames+v.decay_frames)
            t=np.arange(size)/RATE
            noise=random_for(d.seed,note.id).uniform(-1,1,size)
            tone=np.sin(2*np.pi*(v.frequency.as_dsp_float()*t+v.frequency.as_dsp_float()*.006*(1-np.exp(-t*100))))
            envelope=np.exp(-7*np.arange(size)/(note.duration_frames+v.decay_frames))
            output[note.start_frame:note.start_frame+size]+=d.level.as_dsp_float()*note.velocity*((1-v.noise.as_dsp_float())*tone+v.noise.as_dsp_float()*noise)*envelope
        return output


class SumAudio(AudioComponent):
    def process_block(self,notes,inputs,block,state): return DeviceAudio({'out':blocks.current(inputs)},{})
    def process(self,notes,inputs,frames): return DeviceAudio({'out':inputs['in']},{})


class DrumKitInstrument(CompositeAudioComponent):
    def __init__(self,definition,voices):
        self.definition=definition
        super().__init__(definition.component,{**{v.voice.id:v for v in voices},'sum':SumAudio()})


class DrumKitFactory:
    implementation_id='submediant.authored-drum-kit-v1'

    def create(self,definition: DrumKitDefinition):
        return DrumKitInstrument(definition,tuple(DrumGenerator(definition,v) for v in definition.voices))


class Amplifier(AudioComponent):
    process_block=blocks.amplifier
    def input_history(self): return (InputHistory('in',self.definition.filter_frames-1),)
    def __init__(self,definition): self.definition=definition

    def process(self,notes,inputs,frames):
        d=self.definition;audio=inputs['in'];drive=d.drive.as_dsp_float()
        driven=np.tanh(audio*drive)/drive if drive else audio
        # Finite causal response: cascade first-order high/low cut filters.
        # No added scheduling latency; the phase response is part of the model.
        a=np.exp(-2*np.pi*d.low_cut_hz.as_dsp_float()/RATE);b=np.exp(-2*np.pi*d.high_cut_hz.as_dsp_float()/RATE)
        high=-(1-a)*a**np.arange(d.filter_frames);high[0]+=1
        high[-1]-=high.sum()  # Exact zero DC in the finite high-pass response.
        low=(1-b)*b**np.arange(d.filter_frames)
        response=np.convolve(np.convolve(high,low),low)[:d.filter_frames]
        result=np.convolve(driven,response)[:frames]*d.gain.as_dsp_float()
        return DeviceAudio({'out':result},{})


class AmplifierFactory:
    implementation_id='submediant.warm-bandlimited-amp-v1'
    def create(self,definition: AmplifierDefinition):
        from .session_equipment import AmplifierFamilyDefinition
        if isinstance(definition,AmplifierFamilyDefinition):
            return CompositeAudioComponent(definition.component,{'circuit':Amplifier(definition.circuit)})
        return Amplifier(definition)


def finite_convolve(values,kernel,frames):
    if len(kernel)<=64: return np.convolve(values,kernel)[:frames]
    count=len(values)+len(kernel)-1;size=1<<(count-1).bit_length()
    return np.fft.irfft(np.fft.rfft(values,size)*np.fft.rfft(kernel,size),size)[:min(frames,count)]


class CabinetToneFilter(AudioComponent):
    def input_history(self): return (InputHistory('in',len(self.taps)-1),)
    def process_block(self,notes,inputs,block,state): return DeviceAudio({'out':blocks.convolve(inputs['in'],self.taps,block)},{})
    def __init__(self,taps): self.taps=taps
    def process(self,notes,inputs,frames):
        return DeviceAudio({'out':finite_convolve(inputs['in'],self.taps,frames)},{})


class ModalResonator(AudioComponent):
    def input_history(self): return (InputHistory('in',self.mode.frames-1),)
    def process_block(self,notes,inputs,block,state):
        if 'kernel' not in state: state['kernel']=self.kernel
        return DeviceAudio({'out':blocks.convolve(inputs['in'],state['kernel'],block)},{})
    def __init__(self,mode): self.mode=mode
    @property
    def kernel(self):
        mode=self.mode
        n=np.arange(mode.frames);t=n/RATE
        kernel=np.sin(2*np.pi*mode.frequency_hz.as_dsp_float()*t)*np.exp(-np.log(1000)*t/mode.t60_seconds.as_dsp_float())
        fade=max(2,int(mode.frames*.05));kernel[-fade:]*=np.linspace(1,0,fade)
        at_mode=abs(np.sum(kernel*np.exp(-2j*np.pi*mode.frequency_hz.as_dsp_float()*t)))
        return kernel*(mode.gain.as_dsp_float()/max(at_mode,1e-15))
    def process(self,notes,inputs,frames):
        return DeviceAudio({'out':finite_convolve(inputs['in'],self.kernel,frames)},{})


class SilentResonance(AudioComponent):
    def process_block(self,notes,inputs,block,state): return DeviceAudio({'out':np.zeros(block.frames)},{})
    def process(self,notes,inputs,frames): return DeviceAudio({'out':np.zeros(frames)},{})


class Cabinet(CompositeAudioComponent):
    def __init__(self,definition):
        component=definition.component
        if definition.modes:
            resonant=next(c for c in component.children if c.id=='resonance')
            resonance=CompositeAudioComponent(resonant,{**{m.id:ModalResonator(m) for m in definition.modes},'sum':SumAudio()})
        else: resonance=SilentResonance()
        super().__init__(component,{'filter':CabinetToneFilter(tuple(v.as_dsp_float() for v in definition.taps)),'resonance':resonance,'sum':SumAudio()})


class CabinetFactory:
    implementation_id='submediant.finite-modal-cabinet-v2'
    def create(self,definition: CabinetDefinition): return Cabinet(definition)


class AcousticRoom(AudioComponent):
    process_block=blocks.room
    def input_history(self): return (InputHistory('in',self.definition.tail_frames),)
    def __init__(self,definition): self.definition=definition
    def process(self,notes,inputs,frames):
        output=np.zeros(frames)
        for reflection in self.definition.reflections:
            count=max(0,min(len(inputs['in']),frames-reflection.delay_frames))
            output[reflection.delay_frames:reflection.delay_frames+count]+=inputs['in'][:count]*reflection.gain.as_dsp_float()
        return DeviceAudio({'out':output},{})


class RoomFactory:
    implementation_id='submediant.finite-room-reflections-v1'
    def create(self,definition: RoomDefinition): return AcousticRoom(definition)


class Mixer(AudioComponent):
    def process_block(self,notes,inputs,block,state): return DeviceAudio({'out':blocks.current(inputs)*self.definition.gain.as_dsp_float()},{})
    def __init__(self,definition): self.definition=definition
    def process(self,notes,inputs,frames): return DeviceAudio({'out':inputs['in']*self.definition.gain.as_dsp_float()},{})


class MixerChannelAudio(AudioComponent):
    process_block=blocks.mixer_channel
    def input_history(self): return (InputHistory('in',127 if any(getattr(self.definition,n).as_dsp_float()!=0 for n in ('low','mid','high')) else 0),)
    def __init__(self,definition): self.definition=definition
    def process(self,notes,inputs,frames):
        d=self.definition;source=inputs['in']*10**(d.input_db.as_dsp_float()/20)
        if any(getattr(d,n).as_dsp_float()!=0 for n in ('low','mid','high')):
            a=.04*.96**np.arange(128);a/=a.sum()
            b=.45*.55**np.arange(128);b/=b.sum()
            low=np.convolve(source,a)[:frames];high=source-np.convolve(source,b)[:frames];mid=source-low-high
            source=low*10**(d.low.as_dsp_float()/20)+mid*10**(d.mid.as_dsp_float()/20)+high*10**(d.high.as_dsp_float()/20)
        return DeviceAudio({'out':source*d.trim.as_dsp_float()*d.gain.as_dsp_float()},{})


class MixerFactory:
    implementation_id='submediant.session-mixer-v2'
    def create(self,definition: MixerDefinition):
        from .session_equipment import ChannelMixerDefinition
        if isinstance(definition,ChannelMixerDefinition):
            return CompositeAudioComponent(definition.component,{**{c.id:MixerChannelAudio(c) for c in definition.channels},'output':Mixer(definition)})
        return Mixer(definition)


from .bowed_dsp import BowedInstrumentFactory
from .bowed_equipment import BowedInstrumentDefinition


from .xylophone_dsp import XylophoneFactory
from .xylophone_equipment import XylophoneDefinition
from .marimba_equipment import MarimbaDefinition
from .marimba_dsp import MarimbaFactory
from .ukulele_equipment import UkuleleDefinition
from .piano_equipment import PianoDefinition,PianoFactory
from .ukulele_dsp import UkuleleFactory


class CedarFactory:
    """Injection boundary for the accepted physical six-string implementation."""


from .microphone_dsp import MicrophoneFactory,BandlimitedMicrophoneFactory
from .stereo_console_dsp import StereoMixerFactory
from .room_capture_dsp import RoomMicrophoneFactory,BandlimitedRoomMicrophoneFactory,BandedRoomMicrophoneFactory


class EquipmentFactories:
    """Resolved typed factory collaborators, not a runtime service locator."""
    def __init__(self,guitar: GuitarFactory,kit: DrumKitFactory,amp: AmplifierFactory,
                 cabinet: CabinetFactory,room: RoomFactory,mixer: MixerFactory,percussion: PercussionKitFactory,bowed: BowedInstrumentFactory,xylophone: XylophoneFactory,marimba: MarimbaFactory,ukulele: UkuleleFactory,cedar: CedarFactory,microphone: MicrophoneFactory,stereo_mixer: StereoMixerFactory,room_microphone: RoomMicrophoneFactory,bandlimited_microphone: BandlimitedMicrophoneFactory,bandlimited_room_microphone: BandlimitedRoomMicrophoneFactory,banded_room_microphone: BandedRoomMicrophoneFactory,piano: PianoFactory,
                 pedal: PedalFactory, splitter: CombinationSplitterFactory):
        self.guitar,self.kit,self.amp,self.cabinet,self.room,self.mixer=guitar,kit,amp,cabinet,room,mixer
        self.percussion=percussion;self.bowed=bowed
        self.xylophone=xylophone
        self.marimba=marimba
        self.ukulele=ukulele
        self.piano=piano
        self.cedar=cedar
        self.microphone,self.stereo_mixer=microphone,stereo_mixer
        self.pedal=pedal
        self.splitter=splitter
        self.room_microphone=room_microphone
        self.bandlimited_microphone,self.bandlimited_room_microphone=bandlimited_microphone,bandlimited_room_microphone
        self.banded_room_microphone=banded_room_microphone

    def factory_for(self,definition):
        from .microphone_model import MicrophoneDefinition
        from .room_capture_model import RoomMicrophoneDefinition
        from .stereo_console import StereoMixerDefinition
        if isinstance(definition,RoomMicrophoneDefinition):
            return {'1':self.room_microphone,'2':self.bandlimited_room_microphone,
                    '3':self.banded_room_microphone}[definition.model_version]
        if isinstance(definition,MicrophoneDefinition):return self.bandlimited_microphone if definition.model_version=='2' else self.microphone
        if isinstance(definition,StereoMixerDefinition):return self.stereo_mixer
        from .equipment_model import SixStringCedarElectricDefinition
        if isinstance(definition,SixStringCedarElectricDefinition):return self.cedar
        if isinstance(definition,PianoDefinition):return self.piano
        if isinstance(definition,UkuleleDefinition):return self.ukulele
        if isinstance(definition,MarimbaDefinition): return self.marimba
        if isinstance(definition,XylophoneDefinition): return self.xylophone
        if isinstance(definition,BowedInstrumentDefinition): return self.bowed
        if isinstance(definition,StringedInstrumentDefinition): return self.guitar
        if isinstance(definition,PercussionKitDefinition): return self.percussion
        if isinstance(definition,DrumKitDefinition): return self.kit
        if isinstance(definition,CombinationSplitterDefinition): return self.splitter
        if isinstance(definition,PedalDefinition): return self.pedal
        if isinstance(definition,AmplifierDefinition): return self.amp
        if isinstance(definition,CabinetDefinition): return self.cabinet
        if isinstance(definition,RoomDefinition): return self.room
        if isinstance(definition,MixerDefinition): return self.mixer
        raise ValueError('Unsupported equipment definition')

    def implementation_ids(self,definitions):
        values=[]
        for d in definitions:
            name=self.factory_for(d).implementation_id
            require(isinstance(name,str) and name.strip(),'Factory needs a stable implementation identity')
            if self.factory_for(d) is self.cedar:
                values.append((d.id,*self.cedar.implementation_identity()))
            elif isinstance(d,StringedInstrumentDefinition):
                child=self.guitar.strings.implementation_id
                require(isinstance(child,str) and child.strip(),'String factory needs a stable implementation identity')
                values.append((d.id,name,child))
            elif isinstance(d,PercussionKitDefinition): values.append((d.id,*self.percussion.implementation_identity()))
            elif isinstance(d,(XylophoneDefinition,MarimbaDefinition,UkuleleDefinition,PianoDefinition)):
                ids=self.factory_for(d).implementation_identity()
                require(all(isinstance(i,str) and i.strip() for i in ids),'Mallet algorithms require identities')
                values.append((d.id,*ids))
            else: values.append((d.id,name))
        return tuple(values)
