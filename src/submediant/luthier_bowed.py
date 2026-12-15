"""Opt-in Luthier source-law and event-texture experiments; no production defaults."""
from dataclasses import dataclass, field, fields as datafields, replace
import numpy as np
from .component_model import require, number, identity
from .instrument_description import fields, parse_json, canonical_json
from .bowed_source_response import SourceResponseModel, SourceResponseSource, SourceResponseFactory, SourceResponseConfig
from .bowed_continuity import ContinuousBowedOptions, smoothstep
from .bowed_pulse import PulseEnvelope, PulseResponse
from .bowed_performance import Excitation
from .audio_component import DeviceAudio

@dataclass(frozen=True)
class ResearchResponse:
    notch_floor: float=0.
    notch_mix: float=0.
    color: float=0.
    clone_gain: float=0.
    rate_hz: float=120.
    steady: bool=False
    constant_proxy: float=-1.
    def __post_init__(self):
        for n,lo,hi in (('notch_floor',0,.3),('notch_mix',0,1),('color',-8,8),('clone_gain',0,.5),('rate_hz',20,200),('constant_proxy',-1,1)):
            number(getattr(self,n),lo,hi,n)
        require(type(self.steady) is bool,'Expected steady boolean')
        require(self.constant_proxy==-1 or self.constant_proxy>=0,'Expected -1 or bounded constant proxy')

@dataclass(frozen=True)
class ResearchBowedModel(SourceResponseModel):
    research: ResearchResponse=field(default_factory=ResearchResponse)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.research,ResearchResponse),'Expected research response')
        require(not (self.research.notch_mix and self.response.coupling_mix),'Local and broad corrections are separate experiments')
    @classmethod
    def from_source(cls,seed,response=ResearchResponse()):
        require(type(seed) is SourceResponseModel,'Expected source model')
        return cls(**{f.name:getattr(seed,f.name) for f in datafields(SourceResponseModel)},research=response)
    def payload(self):return dict(super().payload(),format='submediant.luthier-bowed-research')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'research bowed model')
        require(d['format']=='submediant.luthier-bowed-research','Unexpected research model')
        response=d.pop('research');fields(response,tuple(ResearchResponse.__dataclass_fields__),'research response')
        d['format']='submediant.bowed-source-response'
        return cls.from_source(SourceResponseModel.parse(canonical_json(d)),ResearchResponse(**response))

class ResearchSource(SourceResponseSource):
    def __init__(self,definition,string,options,pulse):
        super().__init__(definition,string,options);self.pulse=pulse
    @staticmethod
    def corrected_coupling(s,floor,mix):
        return np.where(s<0,-1.,1.)*np.sqrt(s*s+mix*np.maximum(floor**2-s*s,0))
    def weights(self,n):
        h,w=super().weights(n);m=self.definition.model;r=m.research
        if n.bow.excitation is not Excitation.ARCO or not r.notch_mix or not r.notch_floor:return h,w
        position,width=m.contact(n.pitch-self.string.open_pitch.as_int());s=np.sin(np.pi*h*position)
        affected=abs(s)<r.notch_floor
        factor=np.sinc(h*width)/h**m.exponent(n.velocity)*np.exp(-m.damping*h*h)
        denominator=max(float(np.linalg.norm(s*factor)),1e-12)
        correction=self.corrected_coupling(s,r.notch_floor,r.notch_mix)
        corrected=w.copy();corrected[affected]=correction[affected]*factor[affected]/denominator
        return h,corrected
    def proxy(self,n,frames):
        r=self.definition.model.research
        if n.bow.excitation is not Excitation.ARCO or n.gesture is None:return np.zeros(len(frames))
        if r.constant_proxy>=0:
            g=n.gesture
            return np.full(len(frames),r.constant_proxy)*smoothstep((frames-g.start)/120)*smoothstep((g.stop-frames)/120)
        return self.pulse.gate(n,frames,PulseResponse(gate_boost=3))
    def excitation_spans(self,notes,block):
        for span in super().excitation_spans(notes,block):
            color=self.definition.model.research.color
            if color:
                # Reference contact evidence is a texture proxy, not measured force.
                span=replace(span,color=span.color+color*np.log2(1+.5*self.proxy(span.note,span.frames)))
            yield span
    def process_block(self,notes,inputs,block,state):
        original=super().process_block(notes,inputs,block,state).outputs['out'];r=self.definition.model.research
        if not r.clone_gain:return DeviceAudio({'out':original},{})
        out=original.copy();response=PulseResponse(rate_hz=r.rate_hz,clone_gain=r.clone_gain,steady=r.steady)
        for span in self.excitation_spans(state.notes,block):
            out[span.indices]+=original[span.indices]*r.clone_gain*self.proxy(span.note,span.frames)*self.pulse.cycle(response,span.frames)
        return DeviceAudio({'out':out},{})

class ResearchFactory(SourceResponseFactory):
    def __init__(self,options:ContinuousBowedOptions,pulse:PulseEnvelope):
        super().__init__(options);self.pulse=pulse
    @property
    def implementation_id(self):return 'submediant.luthier-bowed-research-v1:'+identity(self.options)
    def create(self,definition,string):
        if isinstance(definition.model,ResearchBowedModel):return ResearchSource(definition,string,self.options,self.pulse)
        return super().create(definition,string)


class ResearchRuntimeConfig(SourceResponseConfig):
    """Compose opt-in luthier source-law and event-texture experiments; no production defaults.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bowed_harmonic_factory_class()``: ``ResearchFactory``.
        * ``get_pulse_envelope_class()``: ``PulseEnvelope``."""
    def get_bowed_harmonic_factory_class(self):return ResearchFactory
    def get_pulse_envelope_class(self):return PulseEnvelope
    def configure(self):
        super().configure();self.register(PulseEnvelope,self.get_pulse_envelope_class(),singleton=True)
