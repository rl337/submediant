"""Opt-in amplitude-notch ablation and effective note-dynamic spectral slope.

An experimental source response, not a solved bow-friction law. Body and contact
noise remain independent, unchanged graph components.
"""
from dataclasses import dataclass,field,fields as datafields
import numpy as np
from .component_model import require,number,identity
from .instrument_description import parse_json,fields,canonical_json
from .bowed_contact import BowedContactModel,BowedContactSource,BowedContactFactory,BowedContactConfig
from .bowed_performance import Excitation

@dataclass(frozen=True)
class SourceResponse:
    coupling_mix: float=0.
    dynamic_slope: float=0.
    def __post_init__(self):
        number(self.coupling_mix,0,1,'Coupling-notch ablation mix')
        number(self.dynamic_slope,0,2,'Effective dynamic spectral slope')

@dataclass(frozen=True)
class SourceResponseModel(BowedContactModel):
    response: SourceResponse=field(default_factory=SourceResponse)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.response,SourceResponse),'Expected typed source response')
        for velocity in (0.,1.):number(self.exponent(velocity),.25,3.5,'Effective spectral exponent across velocity range')
    def exponent(self,velocity):return self.rolloff-self.response.dynamic_slope*(velocity-.6)
    @classmethod
    def from_contact(cls,seed,response):
        require(type(seed) is BowedContactModel,'Expected frozen contact model')
        return cls(**{f.name:getattr(seed,f.name) for f in datafields(BowedContactModel)},response=response)
    def payload(self):return dict(super().payload(),format='submediant.bowed-source-response')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'source response model')
        require(d['format']=='submediant.bowed-source-response','Unsupported source response format')
        response=d.pop('response');fields(response,tuple(SourceResponse.__dataclass_fields__),'source response')
        d['format']='submediant.bowed-contact-model'
        return cls.from_contact(BowedContactModel.parse(canonical_json(d)),SourceResponse(**response))

class SourceResponseSource(BowedContactSource):
    @staticmethod
    def coupling(sine,mix):
        if mix==0:return sine
        # At exact zero choose positive phase; preserve old sign elsewhere.
        return np.where(sine<0,-1.,1.)*np.sqrt((1-mix)*sine*sine+mix)
    def weights(self,n):
        m=self.definition.model;r=m.response
        if n.bow.excitation is not Excitation.ARCO:return super().weights(n)
        exponent=m.exponent(n.velocity)
        if r.coupling_mix==0 and exponent==m.rolloff:return super().weights(n)
        h=np.arange(1,66,dtype=float);position,width=m.contact(n.pitch-self.string.open_pitch.as_int())
        coupling=self.coupling(np.sin(np.pi*h*position),r.coupling_mix)
        w=coupling*np.sinc(h*width)/h**exponent*np.exp(-m.damping*h*h)
        w/=max(float(np.linalg.norm(w)),1e-12)
        return h,w

class SourceResponseFactory(BowedContactFactory):
    @property
    def implementation_id(self):return 'submediant.source-response-v1:'+identity(self.options)
    def create(self,definition,string):
        if isinstance(definition.model,SourceResponseModel):return SourceResponseSource(definition,string,self.options)
        return super().create(definition,string)

class SourceResponseConfig(BowedContactConfig):
    """Compose opt-in amplitude-notch ablation and effective note-dynamic spectral slope.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bowed_harmonic_factory_class()``: ``SourceResponseFactory``."""
    def get_bowed_harmonic_factory_class(self):return SourceResponseFactory
