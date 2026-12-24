"""Two independent six-string candidates: native Cedar and a velocity-pickup hypothesis."""
from dataclasses import dataclass,asdict,field
import math
import numpy as np
from .audio_component import AudioComponent,DeviceAudio
from .component_model import RATE,require,number,integer
from .instrument_description import fields
from .guitar_scale import GuitarScale, BridgeLoad
from .guitar_strings import StringVoicing,voiced_strings
from .equipment_model import GuitarDefinition,RICH_CEDAR_VOICING
from .equipment_dsp import GuitarFactory
from .string_handling import StringHandlingProfile,StringHandlingRenderer

TUNING=(40,45,50,55,59,64)


@dataclass(frozen=True)
class CedarGuitarModel:
    voicing: StringVoicing
    neck_volume: float=10
    neck_tone: float=10
    bridge_volume: float=0
    bridge_tone: float=10
    qualification: str='Snapshot of the authored Cedar recipe, not measured semi-hollow physics.'
    def __post_init__(self):
        require(isinstance(self.voicing,StringVoicing),'Expected typed Cedar voicing')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing Cedar qualification')
        self.definition('cedar','Cedar')
    @property
    def tuning(self):return TUNING
    @property
    def frets(self):return 24
    def definition(self,id,label):
        return GuitarDefinition(id,label,strings=voiced_strings(TUNING,self.voicing),
            neck_volume=self.neck_volume,neck_tone=self.neck_tone,bridge_volume=self.bridge_volume,bridge_tone=self.bridge_tone)
    @classmethod
    def seed(cls):
        d=GuitarDefinition('cedar','Cedar',strings=voiced_strings(TUNING,RICH_CEDAR_VOICING))
        return cls(d.strings[0].voicing,*(getattr(d,n).as_dsp_float() for n in ('neck_volume','neck_tone','bridge_volume','bridge_tone')))
    def payload(self):return dict(voicing=self.voicing.to_dict(),neck_volume=self.neck_volume,neck_tone=self.neck_tone,
        bridge_volume=self.bridge_volume,bridge_tone=self.bridge_tone,qualification=self.qualification)
    @classmethod
    def parse(cls,d):
        fields(d,('voicing','neck_volume','neck_tone','bridge_volume','bridge_tone','qualification'),'Cedar model')
        fields(d['voicing'],tuple(StringVoicing.__dataclass_fields__),'complete Cedar voicing')
        return cls(**dict(d,voicing=StringVoicing.from_dict(d['voicing'])))


@dataclass(frozen=True)
class GuitarPhysicsModel:
    pluck_fraction: float=.2
    pickup_fraction: float=.18
    pickup_width: float=.025
    fundamental_t60_seconds: float=2.5
    damping_slope: float=.008
    electrical_tau_seconds: float=.00004
    output_scale: float=.025
    mode_count: int=48
    release_frames: int=2400
    handling: StringHandlingProfile | None=None
    qualification: str='Authored normalized pluck and finite-aperture magnetic velocity observation. Positions are fractions of EACH speaking length, not fixed hardware coordinates. Dimensions, string assignment, bridge/body coupling and electrical construction unknown.'
    bridge_load: BridgeLoad | None = field(default=None,metadata={'identity_omit_none':True})
    scale: GuitarScale | None = field(default=None,metadata={'identity_omit_none':True})
    pluck_anchor: str | None = field(default=None,metadata={'identity_omit_none':True})
    def __post_init__(self):
        for name,lo,hi in (('pluck_fraction',.05,.45),('pickup_fraction',.03,.45),('pickup_width',.002,.08),
            ('fundamental_t60_seconds',.3,6),('damping_slope',0,.08),('electrical_tau_seconds',.000005,.0005),('output_scale',.001,.05)):
            number(getattr(self,name),lo,hi,name)
        require(0<=self.pickup_fraction-self.pickup_width/2 and self.pickup_fraction+self.pickup_width/2<=1,'Pickup aperture must stay within speaking length')
        if self.bridge_load is not None:
            require(type(self.bridge_load) is BridgeLoad and self.scale is not None,
                    'Bridge loading requires a dimensional string scale')
        if self.pluck_anchor is not None:
            require(self.pluck_anchor == 'saddle' and self.scale is not None,
                    'Saddle pluck requires a dimensional string scale')
            require(self.pluck_fraction < .25,'Pluck must lie inside speaking length at fret 24')
        if self.scale is not None:
            require(type(self.scale) is GuitarScale,'Expected typed guitar scale')
            self.scale.validate(TUNING)
            if self.qualification == type(self).__dataclass_fields__['qualification'].default:
                object.__setattr__(self,'qualification',
                    'Authored pinned string geometry with fixed saddle pickup and effective losses. '
                    'Open tuning determines tension. No measured instrument or bridge response.')
            require(self.pickup_fraction+self.pickup_width/2 <= .25,
                    'Fixed pickup must fit at fret 24')
        integer(self.mode_count,1,64,'guitar modes');integer(self.release_frames,24,4800,'guitar release')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing guitar physics qualification')
        require(self.handling is None or isinstance(self.handling,StringHandlingProfile) and len(self.handling.strings)==6,'Guitar handling needs six explicit surfaces')
    @property
    def tuning(self):return TUNING
    @property
    def frets(self):return 24
    def pluck_position(self, fret):
        """Position from saddle, normalized to the current speaking length.

        Inspired by PMS home_beta. A stationary hand preserves the distance
        pluck_fraction * open length. Reject unreachable positions at setup.
        """
        return self.pluck_fraction*2**(fret/12) if self.pluck_anchor else self.pluck_fraction

    def payload(self):
        data=asdict(self)
        if self.pluck_anchor is None:del data['pluck_anchor']
        if self.handling is None:del data['handling']
        if self.bridge_load is None:del data['bridge_load']
        else:data['bridge_load']['modes']=[dict(row,shape=list(row['shape'])) for row in data['bridge_load']['modes']]
        if self.scale is None:del data['scale']
        else:data['scale']['courses']=list(data['scale']['courses'])
        return data
    @classmethod
    def parse(cls,d):
        require(isinstance(d,dict),'Expected guitar physics object')
        if 'pluck_anchor' in d:require(d['pluck_anchor']=='saddle','Unsupported pluck anchor')
        expected=tuple(k for k in cls.__dataclass_fields__ if k not in ('handling','scale','bridge_load','pluck_anchor') or k in d)
        fields(d,expected,'guitar physics model')
        return cls(**dict(d,bridge_load=BridgeLoad.parse(d['bridge_load']) if 'bridge_load' in d else None,
                          scale=GuitarScale.parse(d['scale']) if 'scale' in d else None,
                          handling=StringHandlingProfile.parse(d['handling']) if 'handling' in d else None))


def validate_guitar_notes(model,notes,frames):
    from .performance_model import Note
    integer(frames,1,RATE*94,'guitar candidate frames')
    require(isinstance(notes,(tuple,list)) and len(notes)<=1024,'Guitar candidate event limit')
    seen=set();previous={}
    for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
        require(type(n) is Note and n.id not in seen,'Invalid or duplicate guitar note');seen.add(n.id)
        require(n.voice in tuple(f'string-{i}' for i in range(1,7)),'Guitar requires six physical voices')
        opening=TUNING[int(n.voice[-1])-1]
        require(opening<=n.pitch<=opening+24,'Guitar pitch outside declared frets')
        require(not n.bends and n.slide_from is None and n.finger_lift,'Candidate supports ordinary plucks/expanded strums only')
        require(previous.get(n.voice,0)<=n.start_frame,'Overlapping authored same-string notes')
        previous[n.voice]=n.end_frame


@dataclass(frozen=True)
class GuitarCandidateOptions:
    max_work: int=300000000
    max_tails_per_string: int=8
    def __post_init__(self):
        integer(self.max_work,1,300000000,'guitar work bound');integer(self.max_tails_per_string,1,8,'guitar tail limit')


@dataclass(frozen=True)
class GuitarPickupMode:
    harmonic: int
    frequency_hz: float
    velocity_coefficient: float
    gamma: float
    frames: int


class GuitarPhysicsCompiler:
    implementation_id='submediant.normalized-guitar-velocity-pickup-v1'
    def implementation_for(self, model):
        if model.scale is None:
            return self.implementation_id
        return (self.implementation_id+'+pinned-scale-v1'+('+bridge-load-v1' if model.bridge_load else '')
                +('+saddle-pluck-v1' if model.pluck_anchor else ''))

    def modes(self,model,pitch):
        require(model.scale is None,'Dimensional guitar requires a string assignment')
        return self._modes(model,pitch,None,0,None)

    def string_modes(self,model,pitch,voice):
        if model.scale is None:
            return self.modes(model,pitch)
        require(voice in tuple(f'string-{i}' for i in range(1,7)),'Missing physical string')
        index = int(voice[-1])-1
        fret = pitch-model.tuning[index]
        integer(fret,0,24,'fret')
        return self._modes(model,pitch,model.scale.courses[index],fret,index)

    def _modes(self,model,pitch,course,fret,index):
        f0=440*2**((pitch-69)/12);omega0=2*math.pi*f0;modes=[]
        p = model.pluck_position(fret)
        q,width = model.pickup_fraction,model.pickup_width
        if course is not None:
            open_hz = 440*2**((pitch-fret-69)/12)
            omega0 = 2*math.pi*course.partial(open_hz,fret,1)[0]
            q,width = q*2**(fret/12),width*2**(fret/12)
        for n in range(1,model.mode_count+1):
            hz,extra = (f0*n,0.) if course is None else course.partial(open_hz,fret,n)
            if hz>=.98*RATE/2:continue
            omega=2*math.pi*hz;gamma=math.log(1000)*(1+model.damping_slope*(n*n-1))/model.fundamental_t60_seconds
            gamma += extra
            if model.bridge_load is not None:
                loading = model.bridge_load.decay(course,index,fret,n,hz)
                require(loading <= .05*omega,'Bridge exceeds weak-loading range')
                gamma += loading
            # Triangle initial displacement, zero initial velocity. Mean over a
            # rectangular aperture centered at q; n*pi*width/2 -> np.sinc(n*width/2).
            a=2*math.sin(n*math.pi*p)/(math.pi**2*n*n*p*(1-p))
            a*=math.sin(n*math.pi*q)*float(np.sinc(n*width/2))
            # Exact derivative of exp(-gamma*t)*(cos(omega*t)+gamma/omega*sin(omega*t)).
            # Divide by omega0: declared normalized velocity gain, NOT volts/metre.
            coefficient=-a*(omega+gamma*gamma/omega)/omega0*model.output_scale
            modes.append(GuitarPickupMode(n,hz,coefficient,gamma,math.ceil(math.log(1000)/gamma*RATE)))
        return tuple(modes)
    def electrical_kernel(self,model):
        alpha=math.exp(-1/(RATE*model.electrical_tau_seconds))
        return (1-alpha)*alpha**np.arange(128)


class GuitarPhysicsBank(AudioComponent):
    implementation_id='submediant.guitar-pickup-block-bank-v1'
    def __init__(self,model,compiler,options):self.model,self.compiler,self.options=model,compiler,options
    def block_state(self,notes,frames):
        validate_guitar_notes(self.model,notes,frames)
        cache={};entries=[];edges=[];work=0
        for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            key = (n.pitch,n.voice if self.model.scale else None)
            if key not in cache:
                cache[key] = self.compiler.string_modes(self.model,n.pitch,n.voice)
            modes=cache[key];length=min(n.duration_frames+self.model.release_frames,max(m.frames for m in modes))
            require(n.start_frame+length+127<=frames,'Guitar candidate truncates full source/electrical tail')
            bound=sum(abs(m.velocity_coefficient) for m in modes)*n.velocity
            entries.append((n,modes,length));edges.extend(((n.start_frame,1,n.voice,bound),(n.start_frame+length,-1,n.voice,bound)))
            work+=length*len(modes)
        require(work<=self.options.max_work,'Guitar candidate work bound exceeded')
        active={};headroom=0
        for _,delta,voice,bound in sorted(edges):
            active[voice]=active.get(voice,0)+delta;headroom+=delta*bound
            require(active[voice]<=self.options.max_tails_per_string and headroom<.95,'Guitar tail density/headroom exceeded')
        return dict(entries=tuple(entries),kernel=self.compiler.electrical_kernel(self.model))
    def source_window(self,state,first,last):
        values=np.zeros(last-first)
        for note,modes,length in state['entries']:
            a=max(first,note.start_frame);b=min(last,note.start_frame+length)
            if b<=a:continue
            ages=np.arange(a-note.start_frame,b-note.start_frame,dtype=float);t=ages/RATE;current=np.zeros(len(t))
            for m in modes:
                fade=max(2,math.ceil(m.frames*.05))
                current+=m.velocity_coefficient*np.exp(-m.gamma*t)*np.sin(2*math.pi*m.frequency_hz*t)*np.clip((m.frames-1-ages)/(fade-1),0,1)
            release=np.clip((ages-note.duration_frames)/self.model.release_frames,0,1)
            current*=.5*(1+np.cos(np.pi*release))*note.velocity
            values[a-first:b-first]+=current
        return values
    def window(self,state,first,last):
        # Recompute a bounded 127-sample source lookback from absolute ages.
        start=max(0,first-127);source=self.source_window(state,start,last)
        result=np.convolve(source,state['kernel'])[first-start:last-start]
        require(np.isfinite(result).all() and np.max(abs(result),initial=0)<1,'Guitar candidate headroom exceeded')
        return DeviceAudio({'out':result},{})
    def process(self,notes,inputs,frames):
        require(not inputs,'Guitar candidate has no audio inputs');state=self.block_state(notes,frames)
        try:return self.window(state,0,frames)
        finally:self.release_block_state(state)
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Guitar candidate has no audio inputs');return self.window(state,block.start,block.end)


class HandlingGuitarPhysicsBank(GuitarPhysicsBank):
    implementation_id='submediant.guitar-pickup-handling-bank-v1'
    def __init__(self,model,compiler,options,handling):
        super().__init__(model,compiler,options);self.handling=handling
    def block_state(self,notes,frames):
        state=super().block_state(notes,frames)
        events=self.handling.plan(self.model.handling,notes,TUNING,self.model.output_scale)
        require(len(events)<=3*len(notes),'Handling event bound')
        work=sum(length*len(modes) for _,modes,length in state['entries'])
        work+=sum((e.frames+127)*self.handling.work_per_frame for e in events)
        require(work<=self.options.max_work,'Combined string/handling work bound exceeded')
        edges=[]
        for n,modes,length in state['entries']:
            bound=sum(abs(m.velocity_coefficient) for m in modes)*n.velocity
            edges.extend(((n.start_frame,1,bound,None),(n.start_frame+length+127,-1,bound,None)))
        for e in events:
            require(e.start+e.frames+127<=frames,'Handling truncates source/electrical tail')
            edges.extend(((e.start,1,e.amplitude,e.voice),(e.start+e.frames+127,-1,e.amplitude,e.voice)))
        headroom=0;active={}
        for _,direction,bound,voice in sorted(edges,key=lambda row:(row[0],row[1],row[2],row[3] or '')):
            headroom+=direction*bound
            require(headroom<.95,'Combined string/handling headroom exceeded')
            if voice is not None:
                active[voice]=active.get(voice,0)+direction
                require(active[voice]<=3*self.options.max_tails_per_string,'Handling tail density exceeded')
        state['handling_events']=events;return state
    def window(self,state,first,last):
        start=max(0,first-127);source=self.source_window(state,start,last)
        # Keep convolution operand order identical even for initial blocks shorter
        # than the FIR. Right padding cannot affect the causal requested prefix.
        if len(source)<128:source=np.pad(source,(0,128-len(source)))
        result=np.convolve(source,state['kernel'])[first-start:last-start]
        require(np.isfinite(result).all() and np.max(abs(result),initial=0)<1,'Guitar handling headroom exceeded')
        return DeviceAudio({'out':result},{})
    def source_window(self,state,first,last):
        source=super().source_window(state,first,last)
        if state['handling_events']:source+=self.handling.window(state['handling_events'],first,last)
        return source


class GuitarCandidateFactory:
    implementation_id='submediant.two-path-guitar-candidate-v1'
    def __init__(self,native: GuitarFactory,compiler: GuitarPhysicsCompiler,options: GuitarCandidateOptions,handling: StringHandlingRenderer):
        self.native,self.compiler,self.options,self.handling=native,compiler,options,handling
    def implementation_identity(self,model):
        if isinstance(model,CedarGuitarModel):return (self.implementation_id,self.native.implementation_id,self.native.strings.implementation_id)
        if model.handling is not None:return (self.implementation_id,self.compiler.implementation_for(model),HandlingGuitarPhysicsBank.implementation_id,self.handling.implementation_id)
        return (self.implementation_id,self.compiler.implementation_for(model),GuitarPhysicsBank.implementation_id)
    def create(self,model):
        if isinstance(model,CedarGuitarModel):return self.native.create(model.definition('candidate','Cedar candidate'))
        require(isinstance(model,GuitarPhysicsModel),'Expected supported guitar candidate')
        if model.handling is not None:return HandlingGuitarPhysicsBank(model,self.compiler,self.options,self.handling)
        return GuitarPhysicsBank(model,self.compiler,self.options)
    def render_note(self,model,pitch,voice,frames=21600):
        from .performance_model import Note
        note=Note('reference',0,48000,pitch,1,voice)
        validate_guitar_notes(model,(note,),60000)
        component=self.create(model)
        # Calibration is an explicitly recorded prefix of an otherwise complete note.
        if isinstance(model,GuitarPhysicsModel):
            state=component.block_state((note,),60000)
            try:return component.window(state,0,frames).outputs['out']
            finally:component.release_block_state(state)
        # Native Cedar full graph preserves exact recipe/pressure/pickup behavior.
        return component.process((note,),{},60000).outputs['out'][:frames]
