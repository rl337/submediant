"""Opt-in playable bowed hypotheses: prescribed modal drive, not a friction solver."""
from dataclasses import dataclass,replace,asdict,field
from typing import ClassVar
import json
import numpy as np
from .component_model import require,number,identity
from .instrument_description import canonical_json,parse_json,fields
from .bowed_equipment import BowedInstrumentDefinition,BowedStringSetup,BowedSynthesisProfile,BodyMode
from .bowed_continuity import ContinuousBowedConfig,ContinuousHarmonicSource,ContinuousHarmonicSourceFactory,ContinuousBowedOptions
from .bowed_performance import Excitation

TUNINGS={'violin':(55,62,69,76),'viola':(48,55,62,69),'cello':(36,43,50,57)}
SCRATCH_BOUNDS=(('bow_fraction',.04,.3),('rolloff',.5,2),('contact_width',.002,.08),('damping',0,.008),('body_scale',.75,1.25),('body_gain',0,1))
EXTENDED_BOUNDS=(('color',-12,12),('body_gain',0,1),('bite',0,.12))

@dataclass(frozen=True)
class BowedPhysicsModel:
    family: str
    path: str
    profile: BowedSynthesisProfile
    bow_fraction: float=.12
    rolloff: float=1.
    contact_width: float=.02
    damping: float=.0005
    body_scale: float=1.
    body_gain: float=.4
    color: float=0.
    bite: float=.018
    def __post_init__(self):
        require(self.family in TUNINGS and self.path in ('scratch','extended'),'Unsupported bowed family/path')
        require(isinstance(self.profile,BowedSynthesisProfile),'Expected frozen profile snapshot')
        for n,lo,hi in (*SCRATCH_BOUNDS,('color',-12,12),('bite',0,.12)):number(getattr(self,n),lo,hi,n)
    @property
    def bounds(self):return SCRATCH_BOUNDS if self.path=='scratch' else EXTENDED_BOUNDS
    @property
    def resolved_profile(self):
        return replace(self.profile,modes=tuple(replace(m,frequency=m.frequency*self.body_scale) for m in self.profile.modes))
    def payload(self):return dict(format='submediant.playable-bowed-model',version=1,**asdict(self))
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'bowed model')
        require(d.pop('format')=='submediant.playable-bowed-model' and type(d['version']) is int and d.pop('version')==1,'Unsupported bowed model version')
        p=d['profile'];fields(p,tuple(BowedSynthesisProfile.__dataclass_fields__),'profile')
        d['profile']=BowedSynthesisProfile(**dict(p,modes=tuple(BodyMode(**m) for m in p['modes'])))
        return cls(**d)
    @property
    def identity(self):return identity(self)


def scratch_model(family):
    require(family in TUNINGS,'Unsupported family')
    # Authored priors, not measured dimensions or fitted cello spectra reused as upper strings.
    modes={'violin':(280,460,700,1100,1800),'viola':(220,360,560,850,1400),'cello':(95,150,230,370,620)}[family]
    spec=dict(family=family,modes=modes,source='periodic point drive with finite contact width')
    profile=BowedSynthesisProfile('physics-'+family,tuple(float(x) for x in np.geomspace(90,10000,13)),(0.,)*13,(1.,3.,9.,27.,65.),(0.,)*5,
        (.008,.06,.3,.7),tuple(BodyMode(f,.12 if family=='violin' else .16 if family=='viola' else .22,g) for f,g in zip(modes,(.35,.4,.3,.2,.12))),
        '0'*40,(('authored-independent-prior',identity(spec)),))
    return BowedPhysicsModel(family,'scratch',profile)

@dataclass(frozen=True)
class PhysicsBowedDefinition(BowedInstrumentDefinition):
    model: BowedPhysicsModel=field(kw_only=True)
    string_count: ClassVar[int]=4
    KIND: ClassVar[str]='experimental-physics-bowed'
    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.model,BowedPhysicsModel),'Missing bowed model')
        require(tuple(s.open_pitch.as_int() for s in self.strings)==TUNINGS[self.model.family],'Bowed family/tuning mismatch')
        require(self.profile==self.model.resolved_profile,'Bowed profile/model mismatch')
    @property
    def component(self):return replace(super().component,exposed_interface_only=True)


def definition(model,id=None,level=.6):
    return PhysicsBowedDefinition(id or model.family,model.family.title()+' / '+model.path,model=model,
        strings=tuple(BowedStringSetup(f'string-{i+1}',p) for i,p in enumerate(TUNINGS[model.family])),profile=model.resolved_profile,
        level=level,body_gain=model.body_gain,color=model.color,bite=model.bite)

class PhysicsHarmonicSource(ContinuousHarmonicSource):
    def weights(self,n):
        m=self.definition.model
        if m.path=='extended':return super().weights(n)
        # Source-only modal participation. Body is evaluated by the actual persistent filter graph.
        h=np.arange(1,66,dtype=float)
        if n.bow.excitation is Excitation.ARCO:
            w=np.sin(np.pi*h*m.bow_fraction)*np.sinc(h*m.contact_width)/h**m.rolloff*np.exp(-m.damping*h*h)
        else:
            # Independent triangular displacement prior; unchanged continuous phase/release machinery.
            w=np.sin(np.pi*h*m.bow_fraction)/h**2*np.sinc(h*m.contact_width)
        w/=max(float(np.linalg.norm(w)),1e-12)
        return h,w

class PhysicsHarmonicFactory(ContinuousHarmonicSourceFactory):
    @property
    def implementation_id(self):return 'submediant.prescribed-modal-bow-v1:'+identity(self.options)
    def create(self,definition,string):
        require(isinstance(definition,PhysicsBowedDefinition),'Physics factory needs explicit models for every bowed instrument')
        return PhysicsHarmonicSource(definition,string,self.options)

class PhysicsBowedConfig(ContinuousBowedConfig):
    """Compose opt-in playable bowed hypotheses: prescribed modal drive, not a friction solver.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bowed_harmonic_factory_class()``: ``PhysicsHarmonicFactory``.
        * ``get_continuous_bowed_options()``: ``ContinuousBowedOptions(portamento_frames=288)``."""
    def get_bowed_harmonic_factory_class(self):return PhysicsHarmonicFactory
    def get_continuous_bowed_options(self):return ContinuousBowedOptions(portamento_frames=288)
