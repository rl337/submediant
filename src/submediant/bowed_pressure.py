"""Opt-in model-owned effective pressure response; not a solved friction law."""
from dataclasses import dataclass, field, fields as dataclass_fields, replace
import math
import numpy as np
from .component_model import require, number, identity
from .instrument_description import parse_json, fields, canonical_json
from .bowed_contact import BowedContactModel, BowedContactSource, BowedContactFactory, BowedContactConfig
from .bowed_continuity import ContinuousBowedOptions
from .bowed_dsp import BowContactNoise, ContactNoiseFactory, editorial_controls
from .bowed_performance import Excitation


@dataclass(frozen=True)
class PressureResponse:
    reference_pressure: float = .6
    attack_seconds: float = .026
    attack_exponent: float = 0.
    sustain_exponent_delta: float = 0.
    color_slope: float = 0.
    contact_exponent_delta: float = 0.

    def __post_init__(self):
        for name,lo,hi in (('reference_pressure',.1,.9),('attack_seconds',.008,.06),
                           ('attack_exponent',-.75,.75),('sustain_exponent_delta',-.3,.6),
                           ('color_slope',-8,8),('contact_exponent_delta',0,2)):
            number(getattr(self,name),lo,hi,name)
        # Every law is monotonic in clipped pressure; extrema occur at these endpoints.
        for p in (.05,1.):
            r=p/self.reference_pressure
            number(self.attack_seconds*r**self.attack_exponent,.003,.25,'Resulting attack time')
            number(r**self.sustain_exponent_delta,.1,4.,'Resulting sustain multiplier')
            number(r**self.contact_exponent_delta,0,8.,'Resulting contact multiplier')
            number(self.color_slope*math.log2(r),-48,48,'Resulting color delta')

    @property
    def neutral(self):
        return (self.attack_seconds==.026 and self.attack_exponent==0 and self.sustain_exponent_delta==0
                and self.color_slope==0 and self.contact_exponent_delta==0)


@dataclass(frozen=True)
class PressureBowedModel(BowedContactModel):
    pressure_response: PressureResponse = field(default_factory=PressureResponse)

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.pressure_response,PressureResponse),'Expected typed pressure response')

    @classmethod
    def from_contact(cls, model, response):
        require(type(model) is BowedContactModel,'Expected a frozen contact-model seed')
        return cls(**{f.name:getattr(model,f.name) for f in dataclass_fields(BowedContactModel)},pressure_response=response)

    def payload(self):return dict(super().payload(),format='submediant.pressure-bowed-model')

    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'pressure bowed model')
        require(d['format']=='submediant.pressure-bowed-model','Unexpected pressure model format')
        response=d.pop('pressure_response');fields(response,tuple(PressureResponse.__dataclass_fields__),'pressure response')
        d['format']='submediant.bowed-contact-model'
        return cls.from_contact(BowedContactModel.parse(canonical_json(d)),PressureResponse(**response))


@dataclass(frozen=True)
class PressureDrive:
    attack_ratio: np.ndarray
    sustain: np.ndarray
    contact: np.ndarray
    color: np.ndarray


class PressureExcitation:
    implementation_id='submediant.effective-bow-pressure-v1'

    def evaluate(self,response,pressure,age=None):
        r=pressure/response.reference_pressure
        one=np.ones(len(pressure));zero=np.zeros(len(pressure))
        sustain=r**response.sustain_exponent_delta if response.sustain_exponent_delta else one
        contact=r**response.contact_exponent_delta if response.contact_exponent_delta else one
        color=response.color_slope*np.log2(r) if response.color_slope else zero
        attack=one
        if age is not None and (response.attack_seconds!=.026 or response.attack_exponent):
            tau=response.attack_seconds*r**response.attack_exponent
            old=(-np.expm1(-age/.026))**2;new=(-np.expm1(-age/tau))**2
            attack=np.divide(new,old,out=np.ones(len(age)),where=old>0)
            attack[tau==.026]=1.
        return PressureDrive(attack,sustain,contact,color)

    def shape(self,span,response,*,contact=False):
        if span.note.bow.excitation is not Excitation.ARCO or response.neutral:return span
        # Explicit exact reference path; avoid extra arithmetic in the old waveform.
        if response.attack_seconds==.026 and np.all(span.pressure==response.reference_pressure):return span
        drive=self.evaluate(response,span.pressure,None if span.note.linked_from else span.t)
        base=span.base_envelope;envelope=span.envelope;color=span.color
        if np.any(drive.attack_ratio!=1):base=base*drive.attack_ratio;envelope=envelope*drive.attack_ratio
        if response.sustain_exponent_delta:envelope=envelope*drive.sustain
        if contact:
            if response.contact_exponent_delta:envelope=envelope*drive.contact
        elif response.color_slope:color=color+drive.color
        # Base includes the pressure-shaped attack, but NOT live sustain/contact response.
        # Contact handoff freezes this base and applies the outgoing live multipliers once.
        return replace(span,base_envelope=base,envelope=envelope,color=color)

    def handoff_multiplier(self,response,pressure):
        drive=self.evaluate(response,pressure)
        result=drive.sustain
        if response.contact_exponent_delta:result=result*drive.contact
        return result


class PressureHarmonicSource(BowedContactSource):
    def __init__(self,definition,string,options,response):
        super().__init__(definition,string,options);self.response=response
    def excitation_spans(self,notes,block):
        for span in super().excitation_spans(notes,block):
            yield self.response.shape(span,self.definition.model.pressure_response)


class PressureContactSource(BowContactNoise):
    def __init__(self,definition,string,response):
        super().__init__(definition,string);self.response=response
    def excitation_spans(self,notes,block):
        for span in super().excitation_spans(notes,block):
            yield self.response.shape(span,self.definition.model.pressure_response,contact=True)
    def outgoing_envelope(self,note,frames):
        envelope=super().outgoing_envelope(note,frames)
        r=self.definition.model.pressure_response
        if not r.sustain_exponent_delta and not r.contact_exponent_delta:return envelope
        pressure,_,_,_=editorial_controls(note,frames,self.definition)
        return envelope*self.response.handoff_multiplier(r,np.clip(pressure,.05,1))


class PressureHarmonicFactory(BowedContactFactory):
    def __init__(self,options:ContinuousBowedOptions,response:PressureExcitation):
        super().__init__(options);self.response=response
    @property
    def implementation_id(self):return 'submediant.pressure-harmonic-v1:'+identity((self.options,self.response.implementation_id))
    def create(self,definition,string):
        if isinstance(definition.model,PressureBowedModel):return PressureHarmonicSource(definition,string,self.options,self.response)
        return super().create(definition,string)


class PressureContactFactory(ContactNoiseFactory):
    def __init__(self,response:PressureExcitation):self.response=response
    @property
    def implementation_id(self):return 'submediant.pressure-contact-v1:'+self.response.implementation_id
    def create(self,definition,string):
        if isinstance(getattr(definition,'model',None),PressureBowedModel):return PressureContactSource(definition,string,self.response)
        return super().create(definition,string)


class PressureBowedConfig(BowedContactConfig):
    """Compose opt-in model-owned effective pressure response; not a solved friction law.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_pressure_excitation_class()``: ``PressureExcitation``.
        * ``get_bowed_harmonic_factory_class()``: ``PressureHarmonicFactory``.
        * ``get_bowed_contact_factory_class()``: ``PressureContactFactory``."""
    def get_pressure_excitation_class(self):return PressureExcitation
    def get_bowed_harmonic_factory_class(self):return PressureHarmonicFactory
    def get_bowed_contact_factory_class(self):return PressureContactFactory
    def configure(self):
        super().configure();self.register(PressureExcitation,self.get_pressure_excitation_class(),singleton=True)
