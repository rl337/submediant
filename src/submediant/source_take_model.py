"""Immutable source-take inventories, separate from historical production formats."""
from dataclasses import dataclass,asdict
from enum import Enum
from .component_model import SignalRef,require,identifier,integer,record,typed_tuple,identity
from .production_model import InputSnapshot,digest,relative_path


class StemRole(Enum):
    EMITTER='emitter'
    DI='di'


def signal_from_dict(value):
    record(value,('path','port'));return SignalRef(tuple(value['path']),value['port'])


@dataclass(frozen=True)
class SourceStem:
    id: str
    role: StemRole
    signal: SignalRef
    frames: int
    rate: int
    tail_frames: int
    latency_frames: int=0
    meaning: str='Recorded source output, including authored source coloration'
    origin_frame: int=0
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.role,StemRole) and isinstance(self.signal,SignalRef),'Expected typed source role/reference')
        integer(self.rate,24000,48000,'source clock');require(self.rate in (24000,48000),'Unsupported take clock')
        integer(self.frames,1,self.rate*244,'stem extent');integer(self.tail_frames,0,self.rate*4,'stem tail')
        integer(self.latency_frames,0,1024,'source algorithmic latency');integer(self.origin_frame,0,0,'source origin')
        require(isinstance(self.meaning,str) and 0<len(self.meaning)<=160,'Missing source meaning')
    def to_dict(self):return {**asdict(self),'role':self.role.value}
    @classmethod
    def from_dict(cls,value):
        record(value,('id','role','signal','frames','rate','tail_frames','latency_frames','meaning','origin_frame'))
        return cls(**{**value,'role':StemRole(value['role']),'signal':signal_from_dict(value['signal'])})


@dataclass(frozen=True)
class TakeObservation:
    signal: SignalRef
    offset: int
    frames: int
    rate: int
    def __post_init__(self):
        require(isinstance(self.signal,SignalRef),'Expected observation signal')
        integer(self.offset,0,2**31-1,'observation offset');integer(self.rate,24000,48000,'observation clock')
        require(self.rate in (24000,48000),'Unsupported observation rate')
        integer(self.frames,1,self.rate*244,'observation extent')
    def to_dict(self):return asdict(self)
    @classmethod
    def from_dict(cls,value):
        record(value,('signal','offset','frames','rate'))
        return cls(**{**value,'signal':signal_from_dict(value['signal'])})


@dataclass(frozen=True)
class SourceTakeRecipe:
    id: str
    inputs: tuple[InputSnapshot,...]
    runtime_id: str
    configuration_id: str
    execution_id: str
    rate: int
    duration_frames: int
    output_frames: int
    monitor_channels: tuple[str,...]
    stems: tuple[SourceStem,...]
    observations: tuple[TakeObservation,...]
    def __post_init__(self):
        identifier(self.id)
        for value in (self.runtime_id,self.configuration_id,self.execution_id):digest(value)
        typed_tuple(self,'inputs',InputSnapshot);typed_tuple(self,'stems',SourceStem);typed_tuple(self,'observations',TakeObservation)
        require({s.role for s in self.inputs}=={'song','studio','binding','resolved-studio'} and len(self.inputs)==4,'Incomplete take snapshots')
        require(len({s.path for s in self.inputs})==4,'Duplicate take snapshot path')
        require(self.rate in (24000,48000) and type(self.rate) is int,'Unsupported source clock')
        integer(self.duration_frames,1,self.rate*240,'take duration');integer(self.output_frames,self.duration_frames,self.rate*244,'take output extent')
        require(isinstance(self.monitor_channels,(tuple,list)) and tuple(self.monitor_channels) in (('FC',),('FL','FR')),'Unsupported monitor channel order')
        object.__setattr__(self,'monitor_channels',tuple(self.monitor_channels))
        require(0<len(self.stems)<=48 and len({s.id for s in self.stems})==len(self.stems),'Invalid stem inventory')
        require(all(s.id not in ('monitor','observations') for s in self.stems),'Reserved source stem id')
        require(len({(s.role,s.signal) for s in self.stems})==len(self.stems),'Duplicate stem role/reference')
        for signal in {s.signal for s in self.stems}:
            require(len({(s.frames,s.rate,s.tail_frames,s.latency_frames) for s in self.stems if s.signal==signal})==1,'One source reference has conflicting timing')
        require(any(s.role is StemRole.EMITTER for s in self.stems),'Take needs acoustic emitters')
        require(all(s.rate==self.rate and s.frames-self.duration_frames==s.tail_frames for s in self.stems),'Stem timing disagrees')
        require(0<len(self.observations)<=512 and len({o.signal for o in self.observations})==len(self.observations),'Invalid observation inventory')
        offset=0
        for observation in self.observations:
            require(observation.offset==offset and observation.rate==self.rate,'Observation bank gaps, overlap or incompatible clocks')
            offset+=observation.frames
        integer(offset,1,2**31-1,'observation bank size')
    @property
    def identity(self):return identity(self)
    @property
    def observation_samples(self):return sum(o.frames for o in self.observations)
    def to_dict(self):
        return dict(format='submediant.source-take',version=1,id=self.id,inputs=[asdict(s) for s in self.inputs],runtimeId=self.runtime_id,
            configurationId=self.configuration_id,executionId=self.execution_id,sampleRate=self.rate,durationFrames=self.duration_frames,
            outputFrames=self.output_frames,monitorChannels=list(self.monitor_channels),stems=[s.to_dict() for s in self.stems],observations=[o.to_dict() for o in self.observations])
    @classmethod
    def from_dict(cls,value):
        record(value,('format','version','id','inputs','runtimeId','configurationId','executionId','sampleRate','durationFrames','outputFrames','monitorChannels','stems','observations'))
        require(value['format']=='submediant.source-take' and type(value['version']) is int and value['version']==1,'Unsupported source-take recipe')
        for key,limit in (('inputs',4),('stems',48),('observations',512)):
            require(isinstance(value[key],list) and len(value[key])<=limit,'Invalid take inventory size')
        for source in value['inputs']:record(source,('role','path','sha256'))
        return cls(value['id'],tuple(InputSnapshot(**s) for s in value['inputs']),value['runtimeId'],value['configurationId'],value['executionId'],
            value['sampleRate'],value['durationFrames'],value['outputFrames'],value['monitorChannels'],tuple(SourceStem.from_dict(s) for s in value['stems']),
            tuple(TakeObservation.from_dict(o) for o in value['observations']))


@dataclass(frozen=True)
class TakeArtifact:
    id: str
    role: str
    path: str
    sha256: str
    parents: tuple[str,...]
    shape: tuple[int,...]
    encoding: str
    def __post_init__(self):
        identifier(self.id);require(self.role in ('stem','observations','monitor'),'Unknown take artifact role')
        relative_path(self.path,'artifacts');digest(self.sha256)
        require(isinstance(self.parents,(tuple,list)) and len(self.parents)==2,'Expected recipe and execution parents')
        for value in self.parents:digest(value)
        object.__setattr__(self,'parents',tuple(self.parents))
        require(isinstance(self.shape,(tuple,list)) and len(self.shape) in (1,2),'Invalid take artifact shape')
        for value in self.shape:integer(value,1,2**31-1,'artifact dimension')
        object.__setattr__(self,'shape',tuple(self.shape))
        require(self.encoding==('pcm16-wave' if self.role=='monitor' else 'float64-npy'),'Invalid take encoding')
        require(len(self.shape)==1 if self.role!='monitor' else len(self.shape)==2 and self.shape[1] in (1,2),'Artifact role/shape mismatch')
    def to_dict(self):return asdict(self)
    @classmethod
    def from_dict(cls,value):
        record(value,('id','role','path','sha256','parents','shape','encoding'));return cls(**value)


@dataclass(frozen=True)
class SourceTakeManifest:
    recipe_id: str
    render_id: str|None=None
    artifacts: tuple[TakeArtifact,...]=()
    def __post_init__(self):
        digest(self.recipe_id)
        if self.render_id is not None:digest(self.render_id)
        typed_tuple(self,'artifacts',TakeArtifact)
        require(len(self.artifacts)<=50 and len({a.id for a in self.artifacts})==len(self.artifacts),'Invalid take artifact inventory')
        require(len({a.path for a in self.artifacts})==len(self.artifacts),'Duplicate artifact locations')
        require(not self.artifacts or self.render_id is not None,'Published take lacks render identity')
    def to_dict(self):return dict(format='submediant.source-take-manifest',version=1,recipeId=self.recipe_id,renderId=self.render_id,artifacts=[a.to_dict() for a in self.artifacts])
    @classmethod
    def from_dict(cls,value):
        record(value,('format','version','recipeId','renderId','artifacts'))
        require(value['format']=='submediant.source-take-manifest' and type(value['version']) is int and value['version']==1,'Unsupported source-take manifest')
        require(isinstance(value['artifacts'],list) and len(value['artifacts'])<=50,'Take artifact count exceeds limit')
        return cls(value['recipeId'],value['renderId'],tuple(TakeArtifact.from_dict(a) for a in value['artifacts']))
