"""Versioned immutable observation indexes and stage fragments; data never owns DSP."""
from dataclasses import dataclass
from enum import Enum
from .component_model import require,record,identifier,integer,typed_tuple,identity
from .production_model import digest,relative_path
from .observation_plan_model import StageSelection
from .observation_codec import selection_dict,selection_from


class ObservationProvenance(Enum):
    NORMAL_EXECUTION='normal-execution'
    AUTHORED='authored'
    DECLARED='declared-only'


@dataclass(frozen=True)
class ObservationArtifact:
    acquisition_id: str
    spec_id: str
    path: str
    sha256: str
    bytes: int
    records: int
    shape: tuple[int,...]=()
    encoding: str='json-v1'
    lifecycle: str='durable-observation'
    def __post_init__(self):
        identifier(self.acquisition_id);digest(self.spec_id);relative_path(self.path,'artifacts');digest(self.sha256)
        integer(self.bytes,1,2**40,'artifact bytes');integer(self.records,1,2**40,'artifact records')
        require(self.encoding in ('json-v1','float64-npy-v1') and self.lifecycle=='durable-observation','Unknown observation encoding/lifecycle')
        require(isinstance(self.shape,(tuple,list)) and len(self.shape)<=2,'Invalid observation shape')
        object.__setattr__(self,'shape',tuple(integer(n,1,2**40,'array dimension') for n in self.shape))
        require(bool(self.shape)==(self.encoding=='float64-npy-v1'),'Artifact shape/encoding mismatch')
    def to_dict(self):return dict(id=self.acquisition_id,spec=self.spec_id,path=self.path,sha256=self.sha256,bytes=self.bytes,records=self.records,shape=list(self.shape),encoding=self.encoding,lifecycle=self.lifecycle)
    @classmethod
    def from_dict(cls,d):
        record(d,('id','spec','path','sha256','bytes','records','shape','encoding','lifecycle'));return cls(*(d[k] for k in ('id','spec','path','sha256','bytes','records','shape','encoding','lifecycle')))


@dataclass(frozen=True)
class ObservationFragment:
    producer: StageSelection
    lineage_id: str
    parents: tuple[tuple[str,str],...]
    execution_id: str
    audio_hash: str
    artifacts: tuple[ObservationArtifact,...]
    provenance: ObservationProvenance
    def __post_init__(self):
        require(isinstance(self.producer,StageSelection) and not self.producer.pending and self.producer.stage.revision is not None,'Only a completed selected stage may publish observations')
        for d in (self.lineage_id,self.execution_id,self.audio_hash):digest(d)
        require(isinstance(self.parents,(tuple,list)),'Invalid fragment parents')
        require(all(isinstance(p,(tuple,list)) and len(p)==2 for p in self.parents),'Invalid fragment parent record')
        object.__setattr__(self,'parents',tuple((identifier(p[0]),digest(p[1])) for p in self.parents))
        require(tuple(p[0] for p in self.parents)==tuple(p.id for p in self.producer.parents),'Fragment parent order/inventory mismatch')
        typed_tuple(self,'artifacts',ObservationArtifact)
        require(len(self.artifacts)>0 and len({a.acquisition_id for a in self.artifacts})==len(self.artifacts),'Invalid fragment artifact inventory')
        require(isinstance(self.provenance,ObservationProvenance),'Unknown provenance grade')
    def to_dict(self):return dict(format='submediant.observation-fragment',version=1,producer=selection_dict(self.producer),lineage=self.lineage_id,parents=[list(p) for p in self.parents],execution=self.execution_id,audio=self.audio_hash,artifacts=[a.to_dict() for a in self.artifacts],provenance=self.provenance.value)
    @property
    def identity(self):return identity(self.to_dict())
    @classmethod
    def from_dict(cls,d):
        record(d,('format','version','producer','lineage','parents','execution','audio','artifacts','provenance'))
        require(d['format']=='submediant.observation-fragment' and type(d['version']) is int and d['version']==1,'Unsupported observation fragment version')
        return cls(selection_from(d['producer']),d['lineage'],d['parents'],d['execution'],d['audio'],tuple(ObservationArtifact.from_dict(a) for a in d['artifacts']),ObservationProvenance(d['provenance']))


@dataclass(frozen=True)
class FragmentReference:
    stage_id: str
    fragment_id: str
    path: str
    sha256: str
    def __post_init__(self):
        identifier(self.stage_id);digest(self.fragment_id);relative_path(self.path,'artifacts');digest(self.sha256)
    def to_dict(self):return dict(stage=self.stage_id,id=self.fragment_id,path=self.path,sha256=self.sha256)
    @classmethod
    def from_dict(cls,d):
        record(d,('stage','id','path','sha256'));return cls(d['stage'],d['id'],d['path'],d['sha256'])


@dataclass(frozen=True)
class ObservationBundleIndex:
    plan_id: str
    plan_hash: str
    fragments: tuple[FragmentReference,...]=()
    observations: tuple[ObservationArtifact,...]=()
    def __post_init__(self):
        digest(self.plan_id);digest(self.plan_hash);typed_tuple(self,'fragments',FragmentReference);typed_tuple(self,'observations',ObservationArtifact)
        require(len({r.stage_id for r in self.fragments})==len(self.fragments),'Conflicting stage fragments')
        require(len({r.acquisition_id for r in self.observations})==len(self.observations),'Conflicting acquisition inventory')
    @property
    def artifacts(self):return self.fragments+self.observations  # format-neutral publication/recovery path contract
    def to_dict(self):return dict(format='submediant.observation-bundle',version=1,plan=self.plan_id,planHash=self.plan_hash,fragments=[r.to_dict() for r in self.fragments],observations=[a.to_dict() for a in self.observations])
    @classmethod
    def from_dict(cls,d):
        record(d,('format','version','plan','planHash','fragments','observations'))
        require(d['format']=='submediant.observation-bundle' and type(d['version']) is int and d['version']==1,'Unsupported observation bundle format/version')
        return cls(d['plan'],d['planHash'],tuple(FragmentReference.from_dict(r) for r in d['fragments']),tuple(ObservationArtifact.from_dict(a) for a in d['observations']))
