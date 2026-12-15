"""Opt-in independent source/body composition for controlled bowed experiments."""
from dataclasses import dataclass,replace,asdict
from enum import Enum
from .component_model import require,number,identity
from .instrument_description import parse_json,fields
from .bowed_equipment import BowedSynthesisProfile,BodyMode
from .bowed_physics import BowedPhysicsModel,PhysicsHarmonicSource,scratch_model
from .geometry_first_bowed import (GeometryFirstDescription,GeometryFirstCompiler,GeometryFirstBowedModel,
    GeometryFirstHarmonicFactory,GeometryFirstHarmonicSource,GeometryFirstBowedConfig,parse_bowed_candidate)

class SourceLaw(str,Enum):
    LEGACY='legacy'
    STOPPED='stopped-length'

class BodyLaw(str,Enum):
    AUTHORED='authored'
    PHYSICAL='physical'

@dataclass(frozen=True)
class BowedAblationModel(BowedPhysicsModel):
    source_law: SourceLaw=SourceLaw.LEGACY
    pluck_fraction: float=.18
    def __post_init__(self):
        super().__post_init__()
        require(self.path=='scratch' and isinstance(self.source_law,SourceLaw),'Invalid ablation source')
        number(self.pluck_fraction,.02,.5,'Pluck fraction')
        if self.source_law is SourceLaw.STOPPED:
            require(self.bow_fraction>self.contact_width/2 and 4*(self.bow_fraction+self.contact_width/2)<1,'Contact outside supported register')
    @property
    def bounds(self):
        raise ValueError('Fit the offline AblationState; runtime snapshots have no generic fitting bounds')
    def payload(self):return dict(super().payload(),format='submediant.bowed-ablation-model')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'bowed ablation model')
        require(d.pop('format')=='submediant.bowed-ablation-model' and type(d['version']) is int and d.pop('version')==1,'Unsupported ablation format')
        p=d['profile'];fields(p,tuple(BowedSynthesisProfile.__dataclass_fields__),'ablation profile')
        d['profile']=BowedSynthesisProfile(**dict(p,modes=tuple(BodyMode(**m) for m in p['modes'])))
        return cls(**dict(d,source_law=SourceLaw(d['source_law'])))


def combine_models(source,body):
    """Source owns drive coefficients; body owns modes, frequency scale and gain."""
    require(source.family==body.family and source.path==body.path=='scratch','Incompatible donor models')
    # Non-body numeric profile fields must be common; metadata is not executable.
    for name in BowedSynthesisProfile.__dataclass_fields__:
        if name not in ('id','modes','source_commit','source_pins'):
            require(getattr(source.profile,name)==getattr(body.profile,name),'Non-body profile difference: '+name)
    require(source.color==body.color and source.bite==body.bite,'Shared control mismatch')
    law=source.source_law if isinstance(source,BowedAblationModel) else SourceLaw.STOPPED if isinstance(source,GeometryFirstBowedModel) else SourceLaw.LEGACY
    profile=replace(source.profile,modes=body.profile.modes,source_pins=(('source-donor',source.identity),('body-donor',body.identity)))
    return BowedAblationModel(source.family,'scratch',profile,bow_fraction=source.bow_fraction,rolloff=source.rolloff,
        contact_width=source.contact_width,damping=source.damping,body_scale=body.body_scale,body_gain=body.body_gain,
        color=source.color,bite=source.bite,source_law=law,pluck_fraction=getattr(source,'pluck_fraction',.18))

@dataclass(frozen=True)
class AblationState:
    description: GeometryFirstDescription
    source: SourceLaw
    body: BodyLaw
    bow_fraction: float=.12
    bow_distance_mm: float=26.
    rolloff: float=1.
    contact_width: float=.02
    contact_footprint_mm: float=3.25
    damping: float=.0005
    body_scale: float=1.
    stiffness_correction: float=1.
    body_gain: float=.4
    def __post_init__(self):
        require(isinstance(self.description,GeometryFirstDescription) and isinstance(self.source,SourceLaw) and isinstance(self.body,BodyLaw),'Expected typed ablation state')
        for name,lo,hi in self.bounds:number(getattr(self,name),lo,hi,name)
    @classmethod
    def initial(cls,d,source,body):
        return cls(d,source,body,bow_distance_mm=d.bow_distance_mm,contact_footprint_mm=d.contact_footprint_mm,
            rolloff=d.rolloff,damping=d.damping,stiffness_correction=d.stiffness_correction,body_gain=d.body_gain)
    @property
    def bounds(self):
        d=self.description
        source=(('bow_fraction',.04,.3),('rolloff',.5,2),('contact_width',.002,.08),('damping',0,.008)) if self.source is SourceLaw.LEGACY else d.bounds[:4]
        body=('body_scale',.75,1.25) if self.body is BodyLaw.AUTHORED else ('stiffness_correction',.5,2)
        return (*source,body,('body_gain',0,1))
    def report(self):
        active={name:getattr(self,name) for name,lo,hi in self.bounds}
        return dict(source=self.source.value,body=self.body.value,active_parameters=active,
            inactive_parameters={name:getattr(self,name) for name in ('bow_fraction','bow_distance_mm','contact_width','contact_footprint_mm','body_scale','stiffness_correction') if name not in active})

class BowedAblationCompiler:
    def __init__(self,geometry:GeometryFirstCompiler):self.geometry=geometry
    def compile(self,state:AblationState):
        require(isinstance(state,AblationState),'Expected ablation state')
        d=state.description;base=scratch_model(d.family)
        if state.source is SourceLaw.LEGACY:
            source=replace(base,bow_fraction=state.bow_fraction,rolloff=state.rolloff,contact_width=state.contact_width,damping=state.damping)
        else:
            source=self.geometry.compile(replace(d,bow_distance_mm=state.bow_distance_mm,contact_footprint_mm=state.contact_footprint_mm,rolloff=state.rolloff,damping=state.damping))
        body=replace(base,body_scale=state.body_scale,body_gain=state.body_gain) if state.body is BodyLaw.AUTHORED else self.geometry.compile(replace(d,stiffness_correction=state.stiffness_correction,body_gain=state.body_gain))
        return combine_models(source,body)

class BowedAblationFactory(GeometryFirstHarmonicFactory):
    @property
    def implementation_id(self):return 'submediant.bowed-ablation-harmonics-v1:'+identity(self.options)
    def create(self,definition,string):
        if isinstance(definition.model,BowedAblationModel):
            source=GeometryFirstHarmonicSource if definition.model.source_law is SourceLaw.STOPPED else PhysicsHarmonicSource
            return source(definition,string,self.options)
        return super().create(definition,string)

class BowedAblationConfig(GeometryFirstBowedConfig):
    """Compose opt-in independent source/body composition for controlled bowed experiments.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bowed_harmonic_factory_class()``: ``BowedAblationFactory``."""
    def get_bowed_harmonic_factory_class(self):return BowedAblationFactory


def parse_ablation_candidate(raw):
    if parse_json(raw).get('format')=='submediant.bowed-ablation-model':return BowedAblationModel.parse(raw)
    return parse_bowed_candidate(raw)
