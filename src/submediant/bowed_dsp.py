"""Composed harmonic/contact voices and independently persistent body response."""
from itertools import accumulate
from contextlib import ExitStack,closing
from dataclasses import dataclass
from hashlib import sha256
import numpy as np
from scipy import signal
from .audio_component import AudioComponent,ComponentState,DeviceAudio,BlockOptions
from .component_model import RATE,require,identity
from .bowed_performance import PerformedBowedNote,BowedPerformancePlan,Excitation,BowStyle
from .bowed_equipment import BowedInstrumentDefinition
from .equipment_dsp import CompositeAudioComponent,SumAudio


@dataclass(frozen=True)
class OutgoingHarmonic:
    note: PerformedBowedNote
    frequency: float
    color: float
    amplitude: float


@dataclass(frozen=True)
class OutgoingContact:
    note: PerformedBowedNote
    gain: float


@dataclass
class HarmonicState(ComponentState):
    notes: tuple[PerformedBowedNote,...]
    phase: float=0.
    previous: str|None=None
    transition: OutgoingHarmonic|None=None
    last: OutgoingHarmonic|None=None
    old_phase: float=0.
    def close(self):self.notes=();self.transition=None;self.last=None


@dataclass
class ContactState(ComponentState):
    notes: tuple[PerformedBowedNote,...]
    rng: np.random.Generator|None
    noise_zi: np.ndarray
    previous: str|None=None
    transition: OutgoingContact|None=None
    last: OutgoingContact|None=None
    def close(self):self.notes=();self.rng=None;self.noise_zi=np.empty((0,2));self.transition=None;self.last=None


@dataclass
class BodyState(ComponentState):
    feed: np.ndarray
    modes: list[np.ndarray]
    def close(self):self.feed=np.empty((0,2));self.modes.clear()


def editorial_controls(note,frames,definition,*,stroke_color=True):
    pressure=np.full(len(frames),note.bow.pressure.as_dsp_float())
    color=np.full(len(frames),note.bow.color.as_dsp_float()+definition.color.as_dsp_float())
    if stroke_color and note.gesture:color+=note.gesture.color.values(frames)
    if note.mode_contour is not None:
        baseline=note.mode_contour;u=np.clip((frames-baseline.start)/(baseline.stop-baseline.start),0,1)
        auto_pressure=baseline.pressure_delta+baseline.bloom*np.sin(np.pi*u)**2
        auto_color=baseline.color_delta*(.35+.65*u)
        rough=np.full(len(frames),baseline.roughness);depth=np.full(len(frames),baseline.vibrato_depth)
        for contour in note.contours:
            q=contour.weight(frames);u=np.clip((frames-contour.start)/(contour.stop-contour.start),0,1);retain=1-q*contour.intensity
            auto_pressure=auto_pressure*retain+q*(contour.pressure_delta+contour.bloom*np.sin(np.pi*u)**2)
            auto_color=auto_color*retain+q*contour.color_delta*(.35+.65*u)
            rough=rough*retain+q*contour.roughness;depth=depth*retain+q*contour.vibrato_depth
        return pressure+auto_pressure,color+auto_color,rough,depth
    rough=np.zeros(len(frames));depth=np.zeros(len(frames))
    for contour in note.contours:
        q=contour.weight(frames);u=np.clip((frames-contour.start)/(contour.stop-contour.start),0,1)
        pressure+=q*(contour.pressure_delta+contour.bloom*np.sin(np.pi*u)**2)
        color+=q*contour.color_delta*(.35+.65*u)
        rough+=q*contour.roughness;depth+=q*contour.vibrato_depth
    return pressure,color,rough,depth


def phase_span(frequencies,initial):
    values=np.fromiter(accumulate(frequencies,lambda a,b:a+float(b)/RATE,initial=initial),float,count=len(frequencies)+1)[1:]
    return values,float(values[-1]) if len(values) else initial


@dataclass(frozen=True)
class ExcitationSpan:
    note: PerformedBowedNote
    indices: slice
    frames: np.ndarray
    t: np.ndarray
    duration: float
    pressure: np.ndarray
    color: np.ndarray
    rough: np.ndarray
    depth: np.ndarray
    base_envelope: np.ndarray
    envelope: np.ndarray


def excitation_spans(definition,notes,block):
    for i,n in enumerate(notes):
        next_start=notes[i+1].start_frame if i+1<len(notes) else block.total
        release=round(.6*RATE) if n.bow.excitation is Excitation.PIZZICATO else (n.outgoing_transition.stop-n.end_frame if n.crossing_to else 0)
        left=max(block.start,n.start_frame);right=min(block.end,n.end_frame+release,next_start)
        if right<=left:continue
        frames=np.arange(left,right);t=(frames-n.start_frame)/RATE;duration=n.duration_frames/RATE
        pressure,color,rough,depth=editorial_controls(n,frames,definition);pressure=np.clip(pressure,.05,1)
        if n.bow.excitation is Excitation.ARCO:
            attack=np.ones(len(t)) if n.linked_from else (-np.expm1(-t/.026))**2
            if n.crossing_from:attack*=np.sin(np.pi/2*np.clip(t/.009,0,1)**2)
            tail=np.ones(len(t)) if n.linked_to else np.clip((duration-t)/min(.05,duration/3),0,1)
            if n.crossing_to:tail*=np.cos(np.pi/2*np.clip((t-duration)/.009,0,1)**2)
            if n.bow.style is BowStyle.SAUTILLE:tail*=np.clip((duration*.73-t)/max(.001,duration*.18),0,1)
            base=attack*tail*n.amplitude.values(frames)
            if n.linked_from and n.bow.style is not BowStyle.SLUR:base*=1-.12*np.exp(-t/.008)
            envelope=base*(pressure/.6)**.55;envelope*=1+rough*np.sin(2*np.pi*37*t)
        else:
            a,fast,slow,mix=definition.profile.pizzicato
            envelope=(-np.expm1(-t/a))*(mix*np.exp(-t/fast)+(1-mix)*np.exp(-t/slow))
            envelope*=np.clip(t/.003,0,1)*np.exp(-np.maximum(0,t-duration)/.24)*np.clip((duration+.6-t)/.04,0,1)
            base=envelope.copy()
        yield ExcitationSpan(n,slice(left-block.start,right-block.start),frames,t,duration,pressure,color,rough,depth,base,envelope)


class BowedSource(AudioComponent):
    def __init__(self,definition,string):self.definition,self.string=definition,string
    def excitation_spans(self,notes,block):return excitation_spans(self.definition,notes,block)
    def validate_events(self,notes):BowedPerformancePlan.from_notes(notes).validate_for(self.definition)
    def selected(self,notes):return tuple(sorted((n for n in notes if n.string_event.string==self.string.id),key=lambda n:(n.start_frame,n.id)))
    def process(self,notes,inputs,frames):
        output=np.zeros(frames);at=0
        for block in self.audio_blocks(notes,{},frames,BlockOptions()):
            values=block.outputs['out'];output[at:at+len(values)]=values;at+=len(values)
        return DeviceAudio({'out':output},{})


def bowed_frequencies(s,string):
    n=s.note;t=s.t;frames=s.frames;depth=s.depth;cents=np.zeros(len(t));bends=n.string_event.bends
    if bends:cents+=100*np.interp(frames-n.start_frame,[p.offset_frames for p in bends],[p.semitones for p in bends])
    vib=n.string_event.vibrato
    if vib:depth[:]=vib.depth_cents;start=vib.start_fraction;rate=vib.rate_hz
    else:start=.55;rate=5.1
    if n.pitch==string.open_pitch.as_int() or bends and vib is None:depth[:]=0
    vibrato_t=t;vibrato_duration=s.duration
    if vib is None and n.mode_contour is not None:
        vibrato_t=(frames-n.mode_contour.start)/RATE;vibrato_duration=(n.mode_contour.stop-n.mode_contour.start)/RATE
    entrance=np.clip((vibrato_t/vibrato_duration-start)/.15,0,1);cents+=depth*entrance*np.sin(2*np.pi*rate*vibrato_t)
    f0=440*2**((n.pitch-69)/12);frequencies=f0*2**(cents/1200)
    authored_frequency=frequencies if vib or bends else np.full(len(t),f0)
    return frequencies,authored_frequency


class HarmonicStringSource(BowedSource):
    def block_state(self,notes,frames):return HarmonicState(self.selected(notes))
    def weights(self,n):
        profile=self.definition.profile;f0=440*2**((n.string_event.pitch-69)/12)
        h=np.arange(1,min(65,int(.42*RATE/(f0*2**(max((0,*[b.semitones for b in n.string_event.bends]))/12))))+1,dtype=float)
        if n.bow.excitation is Excitation.ARCO:w=h**(-1.08+.44*n.velocity)*np.exp(-(h/(37+21*n.velocity))**1.3)
        else:w=np.sin(np.pi*h*.21)/h*np.exp(-(h/(18+21*n.velocity))**1.35)
        correction=np.interp(np.log(h*f0),np.log(profile.knots),profile.spectral)
        correction+=(1 if n.bow.excitation is Excitation.ARCO else -1)*np.interp(np.log(h),np.log(profile.harmonic_knots),profile.excitation)
        w*=10**(correction/20);w/=max(np.linalg.norm(w),1e-12)
        return h,w
    def process_block(self,notes,inputs,block,state):
        d=self.definition;pitched=np.zeros(block.frames)
        for s in self.excitation_spans(state.notes,block):
            n=s.note;t=s.t;frames=s.frames
            frequencies,authored_frequency=bowed_frequencies(s,self.string)
            if state.previous!=n.id:
                previous=state.last;state.transition=previous if previous and n.incoming_transition and n.incoming_transition.outgoing==previous.note.id else None
                state.old_phase=state.phase;state.previous=n.id
            phase,state.phase=phase_span(frequencies,state.phase)
            h,w=self.weights(n);wave=np.zeros(len(t));arco=n.bow.excitation is Excitation.ARCO
            for harmonic,gain in zip(h,w):
                tilt=10**(np.clip(s.color,-12,12)*np.log2(harmonic)/80)
                decay=1 if arco else np.exp(-t*(harmonic-1)*.45)
                wave+=gain*np.sin(2*np.pi*harmonic*phase-.22*np.sqrt(harmonic))*tilt*decay
            amplitude=s.envelope*n.velocity**.85*.20;incoming=wave*amplitude
            transition=state.transition
            if transition and arco and frames[0]<n.incoming_transition.stop:
                old=transition.note;oh,ow=self.weights(old)
                old_pressure,old_color,old_rough,old_depth=editorial_controls(old,frames,d,stroke_color=False)
                # Authored stroke color is frozen at the outgoing endpoint;
                # editorial scope is still evaluated at the current time.
                old_color+=transition.color-old.bow.color.as_dsp_float()-d.color.as_dsp_float()
                old_age=(frames-old.start_frame)/RATE
                if old.bends or old.bow.vibrato or old.pitch==self.string.open_pitch.as_int():old_depth[:]=0
                old_vibrato_age=old_age;old_vibrato_duration=old.duration_frames/RATE
                if old.mode_contour is not None:
                    old_vibrato_age=(frames-old.mode_contour.start)/RATE;old_vibrato_duration=(old.mode_contour.stop-old.mode_contour.start)/RATE
                old_cents=old_depth*np.clip((old_vibrato_age/old_vibrato_duration-.55)/.15,0,1)*np.sin(2*np.pi*5.1*old_vibrato_age)
                oldphase,state.old_phase=phase_span(transition.frequency*2**(old_cents/1200),state.old_phase)
                oldwave=sum(gain*np.sin(2*np.pi*harmonic*oldphase-.22*np.sqrt(harmonic))*10**(np.clip(old_color,-12,12)*np.log2(harmonic)/80) for harmonic,gain in zip(oh,ow))
                old_envelope=(np.clip(old_pressure,.05,1)/.6)**.55*(1+old_rough*np.sin(2*np.pi*37*old_age))
                seconds=(n.incoming_transition.stop-n.incoming_transition.start)/RATE
                angle=np.pi/2*np.clip(t/seconds,0,1)**2
                arriving=np.where(frames<n.incoming_transition.stop,np.sin(angle),1);departing=np.where(frames<n.incoming_transition.stop,np.cos(angle),0)
                incoming=incoming*arriving+oldwave*transition.amplitude*old_envelope*departing
            pitched[s.indices]+=incoming
            curve_color=float(n.gesture.color.values(frames[-1:])[0]) if n.gesture else 0.
            state.last=OutgoingHarmonic(n,float(authored_frequency[-1]),n.bow.color.as_dsp_float()+d.color.as_dsp_float()+curve_color,float(s.base_envelope[-1]*n.velocity**.85*.20))
        return DeviceAudio({'out':pitched},{})


class BowContactNoise(BowedSource):
    def outgoing_envelope(self,note,frames):
        pressure,color,rough,depth=editorial_controls(note,frames,self.definition)
        age=(frames-note.start_frame)/RATE
        return (np.clip(pressure,.05,1)/.6)**.55*(1+rough*np.sin(2*np.pi*37*age))
    def block_state(self,notes,frames):
        seed=int.from_bytes(sha256(f'{self.definition.seed}:{self.string.id}'.encode()).digest()[:8],'little')
        return ContactState(self.selected(notes),np.random.default_rng(seed),np.zeros((2,2)))
    def process_block(self,notes,inputs,block,state):
        d=self.definition;bite=np.zeros(block.frames);raw=state.rng.standard_normal(block.frames)
        sos=signal.butter(2,[650,7300],btype='bandpass',fs=RATE,output='sos');noise,state.noise_zi=signal.sosfilt(sos,raw,zi=state.noise_zi)
        for s in self.excitation_spans(state.notes,block):
            n=s.note;t=s.t;arco=n.bow.excitation is Excitation.ARCO
            if state.previous!=n.id:
                previous=state.last;state.transition=previous if previous and n.incoming_transition and n.incoming_transition.outgoing==previous.note.id else None;state.previous=n.id
            onset=.3 if n.linked_from else 1
            base=s.base_envelope*(.25+onset*np.exp(-t/.025))*n.velocity*d.bite.as_dsp_float() if arco else np.zeros(len(t))
            gain=s.envelope*(.25+onset*np.exp(-t/.025))*n.velocity*d.bite.as_dsp_float() if arco else np.zeros(len(t))
            contact=n.gesture.contact.values(s.frames) if n.gesture else np.ones(len(t));gain*=contact
            transition=state.transition
            if transition and arco and s.frames[0]<n.incoming_transition.stop:
                old=transition.note;old_envelope=self.outgoing_envelope(old,s.frames)
                seconds=(n.incoming_transition.stop-n.incoming_transition.start)/RATE;angle=np.pi/2*np.clip(t/seconds,0,1)**2
                arriving=np.where(s.frames<n.incoming_transition.stop,np.sin(angle),1);departing=np.where(s.frames<n.incoming_transition.stop,np.cos(angle),0)
                gain=gain*arriving+transition.gain*old_envelope*departing
            bite[s.indices]+=noise[s.indices]*gain
            state.last=OutgoingContact(n,float(base[-1]*contact[-1]))
        return DeviceAudio({'out':bite},{})


class BowedStringAudio(CompositeAudioComponent):
    """One physical string with two actual independently executed source children."""
    def __init__(self,definition,string,harmonic=None,contact=None):
        self.definition,self.string=definition,string
        super().__init__(definition.string_component(string),{'harmonic':harmonic if harmonic is not None else HarmonicStringSource(definition,string),'contact':contact if contact is not None else BowContactNoise(definition,string),'mix':SumAudio()})
    def validate_events(self,notes):BowedPerformancePlan.from_notes(notes).validate_for(self.definition)
    def audio_blocks(self,notes,inputs,frames,options):
        # Direct component callers get the same two children once per block;
        # normal exports execute this declared composite through the spooler.
        self.validate_events(notes)
        require(not inputs,'String voice has no waveform inputs')
        with ExitStack() as stack:
            a=stack.enter_context(closing(self.children['harmonic'].audio_blocks(notes,{},frames,options)))
            b=stack.enter_context(closing(self.children['contact'].audio_blocks(notes,{},frames,options)))
            for harmonic,contact in zip(a,b,strict=True):
                pitched=harmonic.outputs['out'];bite=contact.outputs['out']
                mixed=self.children['mix'].process((),{'in':pitched+bite},len(pitched)).outputs['out']
                yield DeviceAudio({'pitched':pitched,'bite':bite,'out':mixed},{})


class PassiveBowedBody(AudioComponent):
    def __init__(self,definition):
        self.definition=definition;self.feed=signal.butter(2,1000,btype='low',fs=RATE,output='sos');self.filters=[]
        for mode in definition.profile.modes:
            theta=2*np.pi*mode.frequency/RATE;rho=10**(-3/(RATE*mode.t60))
            a=np.array([1,-2*rho*np.cos(theta),rho*rho]);b=np.array([1.,0,-1.])
            z=np.exp(-1j*theta*np.arange(3));b*=mode.gain/abs(np.dot(b,z)/np.dot(a,z));self.filters.append((b,a))
    def block_state(self,notes,frames):return BodyState(np.zeros((1,2)),[np.zeros(2) for _ in self.filters])
    def apply(self,x,state):
        drive,state.feed=signal.sosfilt(self.feed,x,zi=state.feed);out=np.zeros(len(x))
        for i,(b,a) in enumerate(self.filters):
            value,state.modes[i]=signal.lfilter(b,a,drive,zi=state.modes[i]);out+=value
        return out*self.definition.body_gain.as_dsp_float()
    def process(self,notes,inputs,frames):
        state=self.block_state(notes,frames)
        try:return DeviceAudio({'out':self.apply(inputs['in'],state)},{})
        finally:state.close()
    def process_block(self,notes,inputs,block,state):return DeviceAudio({'out':self.apply(inputs['in'].current(),state)},{})


class BowedOutput(AudioComponent):
    def __init__(self,level):self.level=level
    def process(self,notes,inputs,frames):return DeviceAudio({'out':inputs['in']*self.level.as_dsp_float()},{})
    def process_block(self,notes,inputs,block,state):return self.process(notes,{'in':inputs['in'].current()},block.frames)


class HarmonicSourceFactory:
    implementation_id='submediant.harmonic-bowed-source-v1'
    def create(self,definition,string):return HarmonicStringSource(definition,string)


class ContactNoiseFactory:
    implementation_id='submediant.bow-contact-source-v1'
    def create(self,definition,string):return BowContactNoise(definition,string)


class BowedBodyFactory:
    implementation_id='submediant.passive-bowed-body-v1'
    def create(self,definition):return PassiveBowedBody(definition)


class BowedInstrumentAudio(CompositeAudioComponent):
    def __init__(self,definition,children):
        self.definition=definition;super().__init__(definition.component,children)
    def validate_events(self,notes):BowedPerformancePlan.from_notes(notes).validate_for(self.definition)


class BowedInstrumentFactory:
    def __init__(self,harmonics: HarmonicSourceFactory,contact: ContactNoiseFactory,body: BowedBodyFactory):self.harmonics,self.contact,self.body=harmonics,contact,body
    @property
    def implementation_id(self):
        values=(self.harmonics.implementation_id,self.contact.implementation_id,self.body.implementation_id)
        require(all(isinstance(v,str) and v.strip() for v in values),'Bowed child factory needs a stable implementation identity')
        return 'submediant.composed-bowed-v3:'+identity(values)
    def create(self,definition: BowedInstrumentDefinition):
        component=definition.component;bank=next(c for c in component.children if c.id=='strings')
        strings=CompositeAudioComponent(bank,{**{s.id:BowedStringAudio(definition,s,self.harmonics.create(definition,s),self.contact.create(definition,s)) for s in definition.strings},'pitched':SumAudio(),'bite':SumAudio()})
        return BowedInstrumentAudio(definition,{'strings':strings,'body':self.body.create(definition),'output':BowedOutput(definition.level)})
