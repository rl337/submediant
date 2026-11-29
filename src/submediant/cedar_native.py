"""Accepted Cedar runtime: native observations over the shared physical engine."""
from dataclasses import replace,dataclass
from importlib.resources import files
from hashlib import sha256
import json
import math
import numpy as np
from .component_model import require,RATE,ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,SignalRef,musical_in,audio_out
from .equipment_model import panel
from .equipment_dsp import CedarFactory
from .audio_component import AudioComponent,DeviceAudio,BlockOptions
from .guitar_candidate import GuitarPhysicsModel,GuitarPhysicsCompiler,GuitarCandidateOptions,HandlingGuitarPhysicsBank,TUNING
from .string_handling import StringHandlingRenderer
from .sympathetic_resonance import SympatheticResonance,ResonanceProfile,ResonanceControl
from .resonant_instrument import ResonantInstrument,ResonanceDrive


def release_data():
    data=json.loads(files('submediant').joinpath('data/cedar/effective-v1.json').read_text())
    require(data['format']=='submediant.accepted-cedar' and data['version']==1,'Invalid Cedar release')
    return data


def validate_notes(notes):
    from .performance_model import MusicalPart
    from .component_model import InstrumentFamily
    MusicalPart('cedar',InstrumentFamily.STRING,tuple(notes))
    require(len(notes)<=1024,'Cedar event limit')
    for n in notes:
        require(n.voice in tuple(f'string-{i}' for i in range(1,7)),'Cedar requires six physical voices')
        opening=TUNING[int(n.voice[-1])-1]
        require(opening<=n.pitch<=opening+24,'Cedar pitch outside frets')
        require(n.pitch+max((0,*(b.semitones for b in n.bends)))<127,'Cedar bend exceeds supported pitch')


def availability(notes,profile):
    """Authored, anticipatory mute policy; note-off never reopens a receiver."""
    controls=[]
    for i,opening in enumerate(TUNING,1):
        voice=f'string-{i}';start=None
        for note in sorted((n for n in notes if n.voice==voice),key=lambda n:n.start_frame):
            if note.pitch==opening and not note.bends and note.slide_from is None:
                if start is None:start=note.start_frame
            elif start is not None:
                stop=max(0,note.start_frame-profile.mute_frames)
                if stop>start:controls.extend((ResonanceControl(start,voice,True),ResonanceControl(stop,voice,False)))
                start=None
        if start is not None:controls.append(ResonanceControl(start,voice,True))
    return tuple(sorted(controls,key=lambda c:(c.frame,c.voice)))


def cedar_component(d):
    from .panel_arrangement import with_readout_bank,RowContainer
    ports=('out','dry','sympathetic',*(f'string-{i}' for i in range(1,7)))
    root=panel((d.id,),d.label,(('level',d.level),('model','Physical Cedar'),('tuning','E2 A2 D3 G3 B3 E4')),('out',))
    root=ComponentPanel(root.title,(*root.elements,*(DisplayElement(f'string_{i}',f'String {i}',DisplayKind.LED_STRIP,signal=SignalRef((d.id,),f'string-{i}')) for i in range(1,7))))
    c=d.project_component(ComponentDefinition(d.id,d.label,(musical_in(),*(audio_out(p) for p in ports)),panel=root,generator=True))
    return with_readout_bank(c,tuple(f'string_{i}' for i in range(1,7)),RowContainer,beside=True)


def pitch_phase(knots,offsets):
    """Discrete phase integral of piecewise linear semitone trajectories."""
    xp,yp=knots;offsets=np.asarray(offsets,dtype=float)
    pitch=np.interp(offsets,xp,yp);cycles=np.zeros_like(offsets)
    for i,left in enumerate(xp):
        right=xp[i+1] if i+1<len(xp) else float('inf')
        count=np.clip(offsets-left,0,right-left)
        slope=(yp[i+1]-yp[i])/(right-left) if i+1<len(xp) else 0.
        step=math.log(2)*slope/12
        f=440*2**((yp[i]-69)/12)
        cycles+=f*(np.expm1(step*count)/math.expm1(step) if step else count)
    return 440*2**((pitch-69)/12),2*np.pi/RATE*cycles


class ExpressiveCedarBank(HandlingGuitarPhysicsBank):
    implementation_id='submediant.cedar-phase-following-modal-bank-v1'
    def block_state(self,notes,frames):
        validate_notes(notes)
        byid={n.id:n for n in notes};following={n.slide_from:n for n in notes if n.slide_from}
        roots={};root_notes=[]
        for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            roots[n.id]=roots[n.slide_from] if n.slide_from else n.id
            if n.slide_from:continue
            terminal=n
            while terminal.id in following:terminal=following[terminal.id]
            root_notes.append(replace(n,duration_frames=terminal.end_frame-n.start_frame,bends=(),slide_from=None,finger_lift=True))
        state=super().block_state(tuple(root_notes),frames)
        expressive={n.id for n in notes if n.bends or n.slide_from or n.id in following}
        if not expressive:return state
        details={};entries=[];work=0
        root_entries={n.id:(modes,length) for n,modes,length in state['entries']}
        for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
            modes,length=root_entries[roots[n.id]]
            if n.id not in expressive:entries.append((n,modes,length));continue
            xp=[p.offset_frames for p in n.bends];yp=[n.pitch+p.semitones for p in n.bends]
            if not xp or xp[0]!=0:xp.insert(0,0);yp.insert(0,float(n.pitch))
            previous=details.get(n.slide_from)
            age=0;phase0=0.;velocity=n.velocity
            if previous:
                glide=min(960,n.duration_frames)
                target=float(np.interp(glide-1,xp,yp))
                later=[(x,y) for x,y in zip(xp,yp) if x>glide-1]
                xp=[0,glide-1,*[x for x,y in later]];yp=[previous['pitch'],target,*[y for x,y in later]]
                modes=previous['modes'];age=previous['age_end'];phase0=previous['phase_end'];velocity=previous['velocity']
            require(440*2**((max(yp)-69)/12)<RATE/2,'Cedar fundamental exceeds Nyquist')
            length=min(n.duration_frames+(0 if n.id in following else self.model.release_frames),max(0,max(m.frames for m in modes)-age))
            _,terminal=pitch_phase((xp,yp),n.duration_frames)
            details[n.id]=dict(knots=(xp,yp),phase0=phase0,pitch=float(np.interp(n.duration_frames-1,xp,yp)),age=age,age_end=age+n.duration_frames,phase_end=float(phase0+terminal),modes=modes,velocity=velocity)
            n=replace(n,velocity=velocity)
            entries.append((n,modes,length));work+=length*len(modes)
        require(work+sum(length*len(m) for n,m,length in entries if n.id not in expressive)<=self.options.max_work,'Cedar expressive work budget exceeded')
        state['entries']=tuple(entries);state['expression']=details
        slide_starts={(n.voice,n.start_frame) for n in notes if n.slide_from}
        events=self.handling.plan(self.model.handling,notes,TUNING,self.model.output_scale)
        require(all(e.start+e.frames+127<=frames for e in events),'Cedar handling truncation')
        state['handling_events']=tuple(e for e in events if (e.voice,e.start) not in slide_starts or e.kind=='movement')
        return state
    def source_window(self,state,first,last):
        if 'expression' not in state:return super().source_window(state,first,last)
        plain=dict(state,entries=tuple(e for e in state['entries'] if e[0].id not in state['expression']))
        values=super().source_window(plain,first,last)
        for note,modes,length in state['entries']:
            if note.id not in state['expression']:continue
            a=max(first,note.start_frame);b=min(last,note.start_frame+length)
            if b<=a:continue
            d=state['expression'][note.id];offset=np.arange(a-note.start_frame,b-note.start_frame)
            hz,local_phase=pitch_phase(d['knots'],np.minimum(offset,note.duration_frames))
            f0=440*2**((d['pitch']-69)/12)
            phases=d['phase0']+local_phase+2*np.pi*f0*np.maximum(0,offset-note.duration_frames)/RATE
            hz=np.where(offset<note.duration_frames,hz,f0)
            ages=d['age']+offset;t=ages/RATE;current=np.zeros(len(offset))
            for m in modes:
                fade=max(2,math.ceil(m.frames*.05))
                nyquist=np.clip((.98*RATE/2-hz*m.harmonic)/(.08*RATE/2),0,1)
                current+=m.velocity_coefficient*np.exp(-m.gamma*t)*np.sin(phases*m.harmonic)*np.clip((m.frames-1-ages)/(fade-1),0,1)*nyquist
            current*=.5*(1+np.cos(np.pi*np.clip((offset-note.duration_frames)/self.model.release_frames,0,1)))*d['velocity']
            values[a-first:b-first]+=current
        return values


@dataclass(frozen=True)
class CedarExecutionOptions:
    max_work: int=2_000_000_000
    def __post_init__(self):
        require(type(self.max_work) is int and 1<=self.max_work<=2_000_000_000,'Invalid native Cedar work budget')


class NativeCedar(AudioComponent):
    def __init__(self,definition,compiler,options,handling,engine,execution):
        self.definition=definition;self.execution=execution;data=release_data()
        self.model=GuitarPhysicsModel.parse(data['model']);self.profile=ResonanceProfile.parse(data['resonance'])
        self.gain=data['output_gain']*definition.level.as_dsp_float()
        self.bank=ExpressiveCedarBank(self.model,compiler,options,handling);self.engine=engine
        self.kernel=compiler.electrical_kernel(self.model)
    def block_state(self,notes,frames):
        self.definition.validate_events(notes)
        controls=availability(notes,self.profile)
        drive=ResonanceDrive('guitar-pre-electrical',self.bank,tuple(f'string-{i}' for i in range(1,7)),self.kernel,TUNING)
        component=ResonantInstrument(self.bank,drive,self.profile,controls,self.engine)
        state=component.block_state(notes,frames)
        try:
            source,end,bounds,dry_bound=drive.prepare(notes,frames)
            self.bank.release_block_state(source)
            wet_bound=sum(r.gain*sum(a.weight*bounds[a.source] for a in r.routes) for r in self.profile.receivers)
            scan=(dry_bound+wet_bound)*sum(abs(self.kernel))*self.gain>=.98
            entries=state['source']['entries']
            source_work=sum(size*len(modes) for _,modes,size in entries)
            source_work+=sum(e.frames*self.bank.handling.work_per_frame for e in state['source'].get('handling_events',()))
            source_work+=sum(size*len(state['source']['expression'][n.id]['knots'][0])*8 for n,modes,size in entries if n.id in state['source'].get('expression',{}))
            # Playback observes each source three times; the inner ungained scan
            # observes it twice. Count FIRs, receiver modes, history and lookback.
            blocks=math.ceil(frames/2048)
            downstream=frames*(2*len(self.kernel)+sum(len(r.modes)*32 for r in self.profile.receivers))
            lookback=sum((math.ceil(size/2048)+2)*127*len(modes) for n,modes,size in entries)
            work=(3+(2 if scan else 0))*source_work+(2 if scan else 1)*(downstream+lookback)
            require(work<=self.execution.max_work,'Native Cedar aggregate execution budget exceeded')
            if scan:
                # Tight bounded preflight when the triangle inequality is too loose.
                # No limiter or normalization; reject an actually clipping score.
                from .audio_component import AudioBlock
                for first in range(0,frames,2048):
                    block=AudioBlock(first,min(2048,frames-first),frames)
                    values=component.process_block(notes,{},block,state).outputs['out']
                    require(np.max(abs(values),initial=0)*self.gain<.98,'Calibrated Cedar headroom exceeded')
                component.release_block_state(state)
                state=component.block_state(notes,frames)
            return dict(component=component,state=state,controls=controls,work=(2*source_work+downstream+lookback) if scan else 0)
        except BaseException:component.release_block_state(state);raise
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Cedar has no external inputs')
        c=state['component'];s=state['state']
        source=s['source'];cost=block.frames*(2*len(self.kernel)+sum(len(r.modes)*32 for r in self.profile.receivers))
        for n,modes,length in source['entries']:
            count=max(0,min(block.end,n.start_frame+length)-max(0,block.start-127,n.start_frame))
            knots=len(source.get('expression',{}).get(n.id,{}).get('knots',([],[]))[0])
            cost+=3*count*(len(modes)+8*knots)+3
        for e in source.get('handling_events',()):
            count=max(0,min(block.end,e.start+e.frames)-max(0,block.start-127,e.start))
            cost+=3*count*self.bank.handling.work_per_frame+3
        require(state['work']+cost<=self.execution.max_work,'Native Cedar block execution budget exceeded')
        state['work']+=cost
        result=c.process_block(notes,{},block,s)
        outputs={k:result.outputs[k]*self.gain for k in ('out','dry','sympathetic')}
        # Actual per-string pre-electrical drive, not MIDI activity.
        outputs.update({v:x*self.gain for v,x in c.drive.window(s['source'],block.start,block.end).items()})
        require(np.max(abs(outputs['out']),initial=0)<1,'Cedar output headroom exceeded')
        return DeviceAudio(outputs,{})
    def process(self,notes,inputs,frames):
        collected={}
        for block in self.audio_blocks(notes,inputs,frames,BlockOptions(2048)):
            for name,value in block.outputs.items():collected.setdefault(name,[]).append(value)
        return DeviceAudio({k:np.concatenate(v) for k,v in collected.items()},{})
    def release_block_state(self,state):
        if 'component' in state:state['component'].release_block_state(state['state'])
        state.clear()


class PhysicalCedarFactory(CedarFactory):
    implementation_id='submediant.native-physical-cedar-v1'
    def __init__(self,compiler:GuitarPhysicsCompiler,options:GuitarCandidateOptions,handling:StringHandlingRenderer,engine:SympatheticResonance,execution:CedarExecutionOptions):
        self.compiler,self.options,self.handling,self.engine,self.execution=compiler,options,handling,engine,execution
    def implementation_identity(self):
        pin=sha256(files('submediant').joinpath('data/cedar/effective-v1.json').read_bytes()).hexdigest()
        return (self.implementation_id,ExpressiveCedarBank.implementation_id,self.compiler.implementation_id,self.handling.implementation_id,self.engine.implementation_id,ResonantInstrument.implementation_id,'open-attack-until-prefret-mute-v1',pin)
    def create(self,definition):return NativeCedar(definition,self.compiler,self.options,self.handling,self.engine,self.execution)
