"""Finite, L1-bounded observation-domain receivers; no mechanical backreaction."""
from dataclasses import dataclass,asdict
import math
import numpy as np
from scipy.signal import lfilter
from .component_model import RATE,require,number,integer,identifier
from .instrument_description import fields


@dataclass(frozen=True)
class ResonanceMode:
    frequency_hz: float
    t60_seconds: float
    weight: float
    def __post_init__(self):
        number(self.frequency_hz,20,11760,'receiver frequency');number(self.t60_seconds,.02,4,'receiver T60')
        number(self.weight,0,1,'receiver modal weight')
    @property
    def frames(self):return math.ceil(self.t60_seconds*RATE)


@dataclass(frozen=True)
class ResonanceRoute:
    source: str
    weight: float
    def __post_init__(self):identifier(self.source);number(self.weight,0,1,'coupling weight')


@dataclass(frozen=True)
class ResonanceReceiver:
    voice: str
    modes: tuple[ResonanceMode,...]
    routes: tuple[ResonanceRoute,...]
    gain: float
    initially_open: bool=False
    def __post_init__(self):
        identifier(self.voice);number(self.gain,0,.5,'receiver gain');require(type(self.initially_open) is bool,'Receiver availability must be explicit')
        for name,kind,limit in (('modes',ResonanceMode,8),('routes',ResonanceRoute,24)):
            items=getattr(self,name);require(isinstance(items,(list,tuple)) and 1<=len(items)<=limit and all(isinstance(x,kind) for x in items),'Invalid receiver '+name)
            object.__setattr__(self,name,tuple(items))
        require(sum(m.weight for m in self.modes)<=1,'Modal L1 weight budget')
        require(sum(r.weight for r in self.routes)<=1 and len({r.source for r in self.routes})==len(self.routes),'Route weight or uniqueness budget')
        require(all(r.source!=self.voice for r in self.routes),'Sympathetic self-drive is not supported')


@dataclass(frozen=True)
class ResonanceProfile:
    receivers: tuple[ResonanceReceiver,...]
    stage: str
    qualification: str
    mute_frames: int=240
    method: str='finite-observation-weak-coupling-v1'
    def __post_init__(self):
        require(isinstance(self.receivers,(tuple,list)) and 1<=len(self.receivers)<=24 and all(isinstance(r,ResonanceReceiver) for r in self.receivers),'Invalid receiver inventory')
        object.__setattr__(self,'receivers',tuple(self.receivers))
        require(len({r.voice for r in self.receivers})==len(self.receivers),'Duplicate receivers')
        require(sum(r.gain for r in self.receivers)<=.5 and sum(len(r.modes) for r in self.receivers)<=48,'Aggregate receiver gain/mode budget')
        require(self.stage in ('guitar-pre-electrical','ukulele-endpoint','bar-output'),'Unsupported coupling observation stage')
        require(self.method=='finite-observation-weak-coupling-v1','Unsupported coupling method')
        integer(self.mute_frames,1,2400,'receiver mute fade')
        require(isinstance(self.qualification,str) and 0<len(self.qualification)<=2000,'Missing coupling evidence')
    @property
    def tail_frames(self):return max(m.frames for r in self.receivers for m in r.modes)-1
    @property
    def active(self):return any(r.gain and any(m.weight for m in r.modes) and any(a.weight for a in r.routes) for r in self.receivers)
    def payload(self):return asdict(self)
    @classmethod
    def parse(cls,data):
        fields(data,tuple(cls.__dataclass_fields__),'resonance profile');rows=data['receivers']
        require(isinstance(rows,(tuple,list)) and 1<=len(rows)<=24,'Receiver count budget');receivers=[]
        for row in rows:
            fields(row,tuple(ResonanceReceiver.__dataclass_fields__),'receiver')
            require(isinstance(row['modes'],(tuple,list)) and 1<=len(row['modes'])<=8,'Mode count budget')
            require(isinstance(row['routes'],(tuple,list)) and 1<=len(row['routes'])<=24,'Route count budget')
            modes=[];routes=[]
            for m in row['modes']:fields(m,tuple(ResonanceMode.__dataclass_fields__),'mode');modes.append(ResonanceMode(**m))
            for r in row['routes']:fields(r,tuple(ResonanceRoute.__dataclass_fields__),'route');routes.append(ResonanceRoute(**r))
            receivers.append(ResonanceReceiver(**dict(row,modes=tuple(modes),routes=tuple(routes))))
        return cls(**dict(data,receivers=tuple(receivers)))


@dataclass(frozen=True)
class ResonanceControl:
    frame: int
    voice: str
    open: bool
    def __post_init__(self):
        integer(self.frame,0,RATE*94,'resonance control frame');identifier(self.voice)
        require(type(self.open) is bool,'Expected explicit receiver open/mute state')


@dataclass(frozen=True)
class ResonanceOptions:
    max_work: int=150000000
    max_history_samples: int=2400000
    max_block_frames: int=65536
    def __post_init__(self):
        integer(self.max_work,1,150000000,'resonance work bound')
        integer(self.max_history_samples,1,2400000,'resonance history budget')
        integer(self.max_block_frames,1,65536,'resonance block budget')


class SympatheticResonance:
    implementation_id='submediant.finite-observation-receivers-v1'
    def __init__(self,options: ResonanceOptions):self.options=options
    def plan(self,profile,controls,frames):
        require(isinstance(profile,ResonanceProfile),'Expected resonance profile');integer(frames,1,RATE*94,'resonance frames')
        require(isinstance(controls,(tuple,list)) and len(controls)<=4096 and all(type(c) is ResonanceControl for c in controls),'Invalid receiver controls')
        require(len({(c.voice,c.frame) for c in controls})==len(controls),'Duplicate receiver control')
        voices={r.voice for r in profile.receivers}
        require(all(c.voice in voices and c.frame<frames for c in controls),'Receiver control outside inventory/output')
        require(frames*sum(len(r.modes) for r in profile.receivers)<=self.options.max_work,'Resonance work exceeded')
        require(sum(max(m.frames for m in r.modes) for r in profile.receivers)<=self.options.max_history_samples,'Resonance history exceeded')
        schedules={}
        for r in profile.receivers:
            schedule=tuple(sorted((c for c in controls if c.voice==r.voice),key=lambda c:c.frame));opened=r.initially_open;closing=None
            for c in schedule:
                require(c.open!=opened,'Redundant receiver control')
                require(closing is None or c.frame>=closing+profile.mute_frames,'Reopening during mute fade')
                if not c.open:closing=c.frame;require(c.frame+profile.mute_frames<=frames,'Truncated mute fade')
                opened=c.open
            schedules[r.voice]=schedule
        return schedules
    def state(self,profile,controls,frames):
        schedules=self.plan(profile,controls,frames);receivers={}
        for r in profile.receivers:
            poles=tuple(complex(np.exp((-math.log(1000)/m.t60_seconds+2j*math.pi*m.frequency_hz)/RATE)) for m in r.modes)
            receivers[r.voice]=dict(history=np.zeros(max(m.frames for m in r.modes)),z=np.zeros(len(r.modes),complex),
                poles=poles,last=-10**12,open=r.initially_open,closing=None,controls=schedules[r.voice],index=0)
        return dict(profile=profile,receivers=receivers,cursor=0,frames=frames)
    @staticmethod
    def reset(state):state['history'].fill(0);state['z'].fill(0);state['last']=-10**12
    def filtered(self,r,state,u,first):
        # A mode clears at its own exact support, including a new excitation
        # arriving on that boundary. Longer modes retain their shared drive history.
        n=len(u);positions=np.arange(first,first+n)
        seen=np.maximum.accumulate(np.where(u!=0,positions,state['last']))
        prior_seen=np.r_[state['last'],seen[:-1]];gaps=positions-prior_seen
        joined=np.r_[state['history'],u];H=len(state['history']);output=np.zeros(n)
        for i,(mode,pole) in enumerate(zip(r.modes,state['poles'])):
            a=1-abs(pole);corrected=a*(u-pole**mode.frames*joined[H-mode.frames:H-mode.frames+n])
            expired=gaps>=mode.frames
            corrected[expired]=a*u[expired] # No subtraction of an already cleared tail.
            cuts=np.flatnonzero((gaps==mode.frames)|((u!=0)&(gaps>mode.frames)))
            begin=0;values=np.zeros(n)
            for end in (*cuts,n):
                if end>begin:
                    part,z=lfilter([1.],[1.,-pole],corrected[begin:end],zi=[state['z'][i]])
                    values[begin:end]=part.real;state['z'][i]=z[0]
                if end<n:state['z'][i]=0
                begin=end
            values[positions-seen>=mode.frames]=0
            output+=mode.weight*values
        state['history']=joined[-H:].copy();state['last']=int(seen[-1])
        return output*r.gain
    def advance(self,state,drives,first):
        require(first==state['cursor'],'Nonsequential resonance blocks')
        require(isinstance(drives,dict) and drives,'Missing resonance drives')
        count=len(next(iter(drives.values())))
        require(0<count<=self.options.max_block_frames and first+count<=state['frames'],'Receiver block bounds')
        require(all(isinstance(v,np.ndarray) and v.shape==(count,) and np.isfinite(v).all() and np.max(abs(v),initial=0)<=1 for v in drives.values()),'Invalid bounded resonance drive')
        profile=state['profile'];outputs={};last=first+count
        for r in profile.receivers:
            require(all(route.source in drives for route in r.routes),'Missing explicit source route')
            s=state['receivers'][r.voice];u=np.zeros(count)
            for route in r.routes:u+=drives[route.source]*route.weight
            out=np.zeros(count);cursor=first
            while cursor<last:
                while s['index']<len(s['controls']) and s['controls'][s['index']].frame==cursor:
                    c=s['controls'][s['index']];s['index']+=1;s['open']=c.open
                    if c.open:self.reset(s);s['closing']=None
                    else:s['closing']=cursor
                if s['closing'] is not None and cursor>=s['closing']+profile.mute_frames:self.reset(s);s['closing']=None
                boundary=last
                if s['index']<len(s['controls']):boundary=min(boundary,s['controls'][s['index']].frame)
                if s['closing'] is not None:boundary=min(boundary,s['closing']+profile.mute_frames)
                a=cursor-first;b=boundary-first
                if s['open']:out[a:b]=self.filtered(r,s,u[a:b],cursor)
                elif s['closing'] is not None:
                    values=self.filtered(r,s,np.zeros(b-a),cursor)
                    ages=np.arange(cursor,boundary)-s['closing'];out[a:b]=values*.5*(1+np.cos(np.pi*ages/profile.mute_frames))
                cursor=boundary
            outputs[r.voice]=out
        state['cursor']=last;return outputs
