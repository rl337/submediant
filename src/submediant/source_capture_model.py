"""Recapture recipes bind a verified take to independently authored capture/mixes."""
from dataclasses import dataclass,asdict
from .component_model import require,identifier,integer,typed_tuple,record,identity
from .production_model import InputSnapshot,MixRevision,BusLayout,digest,relative_path
from .source_take_model import SourceStem


@dataclass(frozen=True)
class CaptureTrackSpec:
    id: str
    role: str
    frames: int
    latency_frames: int
    alignment_frames: int=0
    origin_frame: int=0
    def __post_init__(self):
        identifier(self.id);require(self.role in ('microphone','di'),'Unknown recapture track role')
        integer(self.frames,1,48000*244,'recorded capture extent')
        integer(self.latency_frames,0,2048,'capture algorithmic latency');integer(self.alignment_frames,0,self.latency_frames,'capture alignment padding');integer(self.origin_frame,0,0,'capture origin')


@dataclass(frozen=True)
class RetainedCaptureRecipe:
    id: str
    source_id: str
    source_manifest_id: str
    runtime_id: str
    processor_id: str
    mixer_id: str
    inputs: tuple[InputSnapshot,...]
    stems: tuple[SourceStem,...]
    stem_hashes: tuple[str,...]
    tracks: tuple[CaptureTrackSpec,...]
    mixes: tuple[MixRevision,...]
    rate: int=24000
    def __post_init__(self):
        identifier(self.id)
        for value in (self.source_id,self.source_manifest_id,self.runtime_id,self.processor_id,self.mixer_id):digest(value)
        typed_tuple(self,'inputs',InputSnapshot);typed_tuple(self,'stems',SourceStem);typed_tuple(self,'tracks',CaptureTrackSpec);typed_tuple(self,'mixes',MixRevision)
        require({s.role for s in self.inputs}=={'studio','resolved-studio'} and len(self.inputs)==2,'Capture needs authored/resolved arrangement snapshots')
        require(len({s.path for s in self.inputs})==len(self.inputs),'Duplicate capture snapshot path')
        require(self.rate in (24000,48000) and type(self.rate) is int,'Unsupported capture clock')
        require(isinstance(self.stem_hashes,(tuple,list)) and len(self.stem_hashes)==len(self.stems),'Invalid source stem hashes')
        for value in self.stem_hashes:digest(value)
        object.__setattr__(self,'stem_hashes',tuple(self.stem_hashes))
        require(0<len(self.stems)<=48 and len({s.id for s in self.stems})==len(self.stems) and all(s.rate==self.rate for s in self.stems),'Invalid referenced stem inventory')
        require(0<len(self.tracks)<=48 and len({t.id for t in self.tracks})==len(self.tracks),'Invalid recapture tracks')
        require(all(t.frames<=self.rate*244 for t in self.tracks),'Capture exceeds clock extent')
        require(len({t.latency_frames for t in self.tracks})==1,'Unaligned captured algorithmic timing')
        require(0<len(self.mixes)<=8 and len({m.id for m in self.mixes})==len(self.mixes),'Invalid recapture mix revisions')
        require(all(s.capture in {t.id for t in self.tracks} for mix in self.mixes for s in mix.strips),'Mix references an unknown capture')
    @property
    def capture_id(self):return identity((self.source_id,self.source_manifest_id,self.inputs,self.stems,self.stem_hashes,self.tracks,self.rate,self.runtime_id,self.processor_id))
    @property
    def identity(self):return identity(self)
    def to_dict(self):
        return dict(format='submediant.retained-capture',version=1,id=self.id,sourceId=self.source_id,sourceManifestId=self.source_manifest_id,
            runtimeId=self.runtime_id,processorId=self.processor_id,mixerId=self.mixer_id,inputs=[asdict(s) for s in self.inputs],stems=[s.to_dict() for s in self.stems],stemHashes=list(self.stem_hashes),
            tracks=[asdict(t) for t in self.tracks],mixes=[m.to_dict() for m in self.mixes],sampleRate=self.rate)
    @classmethod
    def from_dict(cls,value):
        record(value,('format','version','id','sourceId','sourceManifestId','runtimeId','processorId','mixerId','inputs','stems','stemHashes','tracks','mixes','sampleRate'))
        require(value['format']=='submediant.retained-capture' and type(value['version']) is int and value['version']==1,'Unsupported retained-capture recipe')
        for key,limit in (('inputs',2),('stems',48),('stemHashes',48),('tracks',48),('mixes',8)):
            require(isinstance(value[key],list) and len(value[key])<=limit,'Capture inventory exceeds limit')
        for source in value['inputs']:record(source,('role','path','sha256'))
        for track in value['tracks']:record(track,('id','role','frames','latency_frames','alignment_frames','origin_frame'))
        return cls(value['id'],value['sourceId'],value['sourceManifestId'],value['runtimeId'],value['processorId'],value['mixerId'],tuple(InputSnapshot(**s) for s in value['inputs']),
            tuple(SourceStem.from_dict(s) for s in value['stems']),value['stemHashes'],tuple(CaptureTrackSpec(**t) for t in value['tracks']),
            tuple(MixRevision.from_dict(m) for m in value['mixes']),value['sampleRate'])


@dataclass(frozen=True)
class CaptureArtifact:
    id: str
    subject: str
    role: str
    path: str
    sha256: str
    parents: tuple[str,...]
    frames: int
    rate: int
    channels: tuple[str,...]
    def __post_init__(self):
        identifier(self.id);identifier(self.subject);require(self.role in ('capture','mix'),'Unknown recapture artifact role')
        relative_path(self.path,'artifacts');digest(self.sha256)
        require(isinstance(self.parents,(tuple,list)) and 0<len(self.parents)<=49,'Invalid recapture artifact parents')
        for value in self.parents:digest(value)
        object.__setattr__(self,'parents',tuple(self.parents))
        require(self.rate in (24000,48000) and type(self.rate) is int,'Invalid recapture artifact clock');integer(self.frames,1,self.rate*244,'recapture artifact extent')
        require(isinstance(self.channels,(tuple,list)) and tuple(self.channels) in (('mono',),*(layout.channels for layout in BusLayout)),'Invalid channel order')
        object.__setattr__(self,'channels',tuple(self.channels))
        require(self.role!='capture' or self.channels==('mono',),'Capture tracks must be mono')
    def to_dict(self):return asdict(self)
    @classmethod
    def from_dict(cls,value):
        record(value,('id','subject','role','path','sha256','parents','frames','rate','channels'));return cls(**value)


@dataclass(frozen=True)
class RetainedCaptureManifest:
    capture_id: str
    mixes: tuple[MixRevision,...]
    artifacts: tuple[CaptureArtifact,...]=()
    def __post_init__(self):
        digest(self.capture_id);typed_tuple(self,'mixes',MixRevision);typed_tuple(self,'artifacts',CaptureArtifact)
        require(len(self.mixes)<=8 and len({m.id for m in self.mixes})==len(self.mixes),'Invalid published mix revisions')
        require(len(self.artifacts)<=56 and len({a.id for a in self.artifacts})==len(self.artifacts),'Invalid captured artifact inventory')
        require(len({a.path for a in self.artifacts})==len(self.artifacts),'Duplicate capture artifact path')
    def to_dict(self):return dict(format='submediant.retained-capture-manifest',version=1,captureId=self.capture_id,mixes=[m.to_dict() for m in self.mixes],artifacts=[a.to_dict() for a in self.artifacts])
    @classmethod
    def from_dict(cls,value):
        record(value,('format','version','captureId','mixes','artifacts'))
        require(value['format']=='submediant.retained-capture-manifest' and type(value['version']) is int and value['version']==1,'Unsupported capture manifest')
        require(isinstance(value['artifacts'],list) and len(value['artifacts'])<=56 and isinstance(value['mixes'],list) and len(value['mixes'])<=8,'Capture artifact count exceeds limit')
        return cls(value['captureId'],tuple(MixRevision.from_dict(m) for m in value['mixes']),tuple(CaptureArtifact.from_dict(a) for a in value['artifacts']))
