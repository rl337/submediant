"""Streaming endpoint-force proxy and a separately persistent effective body."""
from dataclasses import dataclass
import math
import numpy as np
from .audio_component import AudioComponent,DeviceAudio,InputHistory
from .component_model import RATE,integer,require


@dataclass(frozen=True)
class UkuleleOptions:
    max_work: int=300000000
    max_tails_per_string: int=8
    def __post_init__(self):
        integer(self.max_work,1,300000000,'ukulele work budget')
        integer(self.max_tails_per_string,1,8,'release tail limit')


@dataclass(frozen=True)
class UkuleleMode:
    harmonic: int
    frequency: float
    amplitude: float
    gamma: float
    frames: int


class UkuleleStringCompiler:
    implementation_id='submediant.ukulele-endpoint-force-bends-v2'
    def __init__(self,options: UkuleleOptions):self.options=options
    def modes(self,profile,pitch):
        fundamental=440*2**((pitch-69)/12);p=profile.pluck_fraction;modes=[]
        for n in range(1,profile.modes+1):
            hz=n*fundamental
            if hz>=.98*RATE/2:continue
            # x=0 derivative of triangular displacement. Tension/length scale
            # remains unknown; no displacement observation factor is included.
            amplitude=2*math.sin(n*math.pi*p)/(math.pi*n*p*(1-p))
            amplitude*=math.exp(-.5*(n*math.pi*profile.contact_width)**2)*profile.force_scale
            t60=profile.fundamental_t60_seconds/(1+profile.damping_slope*(n*n-1))
            modes.append(UkuleleMode(n,hz,amplitude,math.log(1000)/t60,math.ceil(t60*RATE)))
        return tuple(modes)
    def plan(self,definition,notes):
        definition.validate_events(notes);profile=definition.profile
        cache={p:self.modes(profile,p) for p in sorted({n.pitch for n in notes})}
        entries=[];edges=[];work=0
        for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            modes=cache[n.pitch];frames=min(n.duration_frames+profile.release_frames,max(m.frames for m in modes))
            bound=sum(abs(m.amplitude)*math.hypot(1,m.gamma/(2*math.pi*m.frequency)) for m in modes)*n.velocity*definition.level.as_dsp_float()
            if n.bends:
                maximum=n.pitch+max((0.,*(p.semitones for p in n.bends)))
                require(all(m.harmonic*440*2**((maximum-69)/12)<.98*RATE/2 for m in modes),
                        'Ukulele bend moves a retained mode outside safe frequency support')
            entries.append((n,modes,frames));work+=frames*(len(modes)+(12*(len(n.bends)+1) if n.bends else 0))
            edges.extend(((n.start_frame,1,n.voice,bound),(n.start_frame+frames,-1,n.voice,bound)))
        require(work<=self.options.max_work,'Ukulele aggregate work budget exceeded')
        active={};level=0.
        for _,delta,voice,bound in sorted(edges):
            active[voice]=active.get(voice,0)+delta;level+=delta*bound
            require(active[voice]<=self.options.max_tails_per_string,'Ukulele release-tail density exceeded')
            require(level<.95,'Ukulele conservative headroom exceeded')
        return tuple(entries)


def bent_fundamental_phase(note,ages):
    """Absolute-age radians: sum f[k] for k=0..age-1, then hold exit pitch.

    Semitone-linear segments give geometric frequency sums. Coefficients,
    damping and retained modes stay fixed at pluck onset; this is a
    phase-following approximation, not a variable-tension string solution.
    """
    points=[(p.offset_frames,note.pitch+p.semitones) for p in note.bends]
    if points[0][0]!=0:points.insert(0,(0,float(note.pitch)))
    cycles=np.zeros_like(ages,dtype=np.float64)
    for i,(left,pitch) in enumerate(points):
        right=points[i+1][0] if i+1<len(points) else math.inf
        count=np.clip(ages-left,0,right-left)
        slope=(points[i+1][1]-pitch)/(right-left) if i+1<len(points) else 0.
        step=math.log(2)*slope/12
        frequency=440*2**((pitch-69)/12)
        cycles+=frequency*(np.expm1(step*count)/math.expm1(step) if step else count)
    return cycles*(2*math.pi/RATE)


class UkuleleStringBank(AudioComponent):
    def __init__(self,definition,compiler):self.definition,self.compiler=definition,compiler
    def block_state(self,notes,frames):
        entries=self.compiler.plan(self.definition,notes)
        require(all(n.start_frame+size<=frames for n,_,size in entries),'Ukulele output would truncate release')
        return dict(entries=entries)
    def validate_events(self,notes):self.compiler.plan(self.definition,notes)
    def window(self,state,first,last):
        outputs={f'string-{i}':np.zeros(last-first) for i in range(1,5)}
        profile=self.definition.profile;level=self.definition.level.as_dsp_float()
        for note,modes,size in state['entries']:
            start=max(first,note.start_frame);end=min(last,note.start_frame+size)
            if start>=end:continue
            ages=np.arange(start-note.start_frame,end-note.start_frame,dtype=np.float64);t=ages/RATE
            values=np.zeros(len(ages))
            phase=bent_fundamental_phase(note,ages) if note.bends else None
            for mode in modes:
                omega=2*math.pi*mode.frequency
                angle=phase*mode.harmonic if phase is not None else omega*t
                motion=mode.amplitude*np.exp(-mode.gamma*t)*(np.cos(angle)+mode.gamma/omega*np.sin(angle))
                fade=max(2,math.ceil(mode.frames*.05))
                motion*=np.clip((mode.frames-1-ages)/(fade-1),0,1)
                values+=motion
            release=np.clip((ages-note.duration_frames)/profile.release_frames,0,1)
            values*=.5*(1+np.cos(np.pi*release))*note.velocity*level
            outputs[note.voice][start-first:end-first]+=values
        total=np.zeros(last-first)
        for values in outputs.values():total+=values
        require(np.isfinite(total).all() and np.max(abs(total),initial=0)<1,'Ukulele headroom exceeded')
        outputs['out']=total;return DeviceAudio(outputs,{})
    def process(self,notes,inputs,frames):
        require(not inputs,'Ukulele string bank has no audio input');state=self.block_state(notes,frames)
        try:return self.window(state,0,frames)
        finally:self.release_block_state(state)
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Ukulele string bank has no audio input');return self.window(state,block.start,block.end)


class UkuleleBodyFactory:
    implementation_id='submediant.ukulele-authored-body-l1-v1'
    def kernel(self,profile):
        t=np.arange(profile.body_frames)/RATE;kernel=np.zeros(profile.body_frames)
        kernel[0]=profile.body_dry
        for m in profile.body_modes:
            values=np.sin(2*np.pi*m.frequency_hz*t)*np.exp(-math.log(1000)*t/m.t60_seconds)
            fade=max(2,math.ceil(profile.body_frames*.05));values[-fade:]*=np.linspace(1,0,fade)
            norm=float(np.sum(abs(values)));require(norm>0,'Silent body mode')
            kernel+=values*(m.weight/norm)
        require(np.sum(abs(kernel))<=1+1e-12,'Body L1 bound exceeded')
        return np.frombuffer(kernel.tobytes(),dtype=np.float64)
    def create(self,profile):
        return UkuleleBody(profile,self)


class UkuleleBody(AudioComponent):
    def __init__(self,profile,factory):self.profile,self.factory=profile,factory
    def input_history(self):return (InputHistory('in',self.profile.body_frames-1),)
    def block_state(self,notes,frames):
        kernel=self.factory.kernel(self.profile)
        require(kernel.shape==(self.profile.body_frames,) and np.isfinite(kernel).all()
            and np.sum(abs(kernel))<=1+1e-12,'Invalid bounded ukulele body kernel')
        return dict(kernel=kernel)
    def process(self,notes,inputs,frames):
        from .equipment_dsp import finite_convolve
        state=self.block_state(notes,frames)
        try:return DeviceAudio({'out':finite_convolve(inputs['in'],state['kernel'],frames)},{})
        finally:self.release_block_state(state)
    def process_block(self,notes,inputs,block,state):
        from . import equipment_blocks
        return DeviceAudio({'out':equipment_blocks.convolve(inputs['in'],state['kernel'],block)},{})


class UkuleleFactory:
    implementation_id='submediant.native-ukulele-expressive-release-v2'
    def __init__(self,compiler: UkuleleStringCompiler,body: UkuleleBodyFactory):self.compiler,self.body=compiler,body
    def implementation_identity(self):return (self.implementation_id,self.compiler.implementation_id,self.body.implementation_id)
    def create(self,definition):
        from .ukulele_equipment import UkuleleDefinition
        from .equipment_dsp import CompositeAudioComponent
        require(isinstance(definition,UkuleleDefinition),'Expected native ukulele')
        return CompositeAudioComponent(definition.component,dict(strings=UkuleleStringBank(definition,self.compiler),body=self.body.create(definition.body_profile)))
