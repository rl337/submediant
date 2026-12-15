"""Opt-in independent nominal stopped-length laws for bow position and footprint."""
from dataclasses import dataclass,replace
import numpy as np
from .component_model import require,number,identity
from .instrument_description import parse_json,fields
from .bowed_equipment import BowedSynthesisProfile,BodyMode
from .bowed_physics import BowedPhysicsModel,PhysicsHarmonicSource
from .bowed_ablation import BowedAblationFactory,BowedAblationConfig,parse_ablation_candidate
from .bowed_performance import Excitation

CONTACT_BOUNDS=(('bow_fraction',.04,.16),('rolloff',.5,2),('contact_width',.002,.018),('damping',0,.008))

@dataclass(frozen=True)
class BowedContactModel(BowedPhysicsModel):
    scale_position: bool=False
    scale_width: bool=False
    pluck_fraction: float=.18
    def __post_init__(self):
        super().__post_init__()
        require(self.path=='scratch' and type(self.scale_position) is bool and type(self.scale_width) is bool,'Invalid contact-law switches')
        number(self.pluck_fraction,.02,.5,'Pluck fraction')
        for offset in range(25):self.contact(offset)
    def contact(self,semitones):
        number(semitones,0,24,'Nominal string register')
        ratio=2**(semitones/12)
        position=self.bow_fraction*ratio if self.scale_position else self.bow_fraction
        width=self.contact_width*ratio if self.scale_width else self.contact_width
        require(position>width/2 and position+width/2<1,'Contact outside supported stopped string')
        return position,width
    @property
    def bounds(self):raise ValueError('Fit the offline ContactState; runtime snapshots have no fitting bounds')
    def payload(self):return dict(super().payload(),format='submediant.bowed-contact-model')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'bowed contact model')
        require(d.pop('format')=='submediant.bowed-contact-model' and type(d['version']) is int and d.pop('version')==1,'Unsupported contact format')
        p=d['profile'];fields(p,tuple(BowedSynthesisProfile.__dataclass_fields__),'contact profile')
        d['profile']=BowedSynthesisProfile(**dict(p,modes=tuple(BodyMode(**m) for m in p['modes'])))
        return cls(**d)

@dataclass(frozen=True)
class ContactState:
    body: BowedPhysicsModel
    scale_position: bool
    scale_width: bool
    bow_fraction: float=.08
    rolloff: float=1.
    contact_width: float=.01
    damping: float=.0005
    def __post_init__(self):
        require(isinstance(self.body,BowedPhysicsModel) and self.body.path=='scratch','Expected fixed scratch body')
        require(type(self.scale_position) is bool and type(self.scale_width) is bool,'Expected boolean contact switches')
        for name,lo,hi in self.bounds:number(getattr(self,name),lo,hi,name)
    @classmethod
    def initial(cls,body,position,width):return cls(body,position,width)
    @property
    def bounds(self):return CONTACT_BOUNDS
    def compile(self):
        b=self.body
        return BowedContactModel(b.family,'scratch',b.profile,bow_fraction=self.bow_fraction,rolloff=self.rolloff,
            contact_width=self.contact_width,damping=self.damping,body_scale=b.body_scale,body_gain=b.body_gain,color=b.color,bite=b.bite,
            scale_position=self.scale_position,scale_width=self.scale_width,pluck_fraction=.18)
    def report(self):return dict(scale_position=self.scale_position,scale_width=self.scale_width,body_donor_identity=self.body.identity,
        active_parameters={name:getattr(self,name) for name,lo,hi in self.bounds})

class BowedContactSource(PhysicsHarmonicSource):
    def weights(self,n):
        m=self.definition.model;h=np.arange(1,66,dtype=float)
        if n.bow.excitation is Excitation.ARCO:
            position,width=m.contact(n.pitch-self.string.open_pitch.as_int())
            w=np.sin(np.pi*h*position)*np.sinc(h*width)/h**m.rolloff*np.exp(-m.damping*h*h)
        else:w=np.sin(np.pi*h*m.pluck_fraction)/h**2
        w/=max(float(np.linalg.norm(w)),1e-12)
        return h,w

class BowedContactFactory(BowedAblationFactory):
    @property
    def implementation_id(self):return 'submediant.bowed-independent-contact-v1:'+identity(self.options)
    def create(self,definition,string):
        if isinstance(definition.model,BowedContactModel):
            require(type(definition.model) is BowedContactModel,'Derived contact model requires its matching excitation factory')
            return BowedContactSource(definition,string,self.options)
        return super().create(definition,string)

class BowedContactConfig(BowedAblationConfig):
    """Compose opt-in independent nominal stopped-length laws for bow position and footprint.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bowed_harmonic_factory_class()``: ``BowedContactFactory``."""
    def get_bowed_harmonic_factory_class(self):return BowedContactFactory


def parse_contact_candidate(raw):
    if parse_json(raw).get('format')=='submediant.bowed-contact-model':return BowedContactModel.parse(raw)
    return parse_ablation_candidate(raw)
