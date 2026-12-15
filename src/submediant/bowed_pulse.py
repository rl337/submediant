"""Opt-in additive tremolo copy of pitched string drive, before passive resonance."""
from dataclasses import dataclass, field, fields as datafields
import numpy as np
from .component_model import require, number, identity, RATE
from .instrument_description import fields, parse_json, canonical_json
from .audio_component import DeviceAudio
from .bowed_contact import BowedContactModel, BowedContactSource, BowedContactFactory, BowedContactConfig
from .bowed_continuity import ContinuousBowedOptions, smoothstep
from .bowed_performance import Excitation

@dataclass(frozen=True)
class PulseResponse:
    rate_hz: float=120.
    clone_gain: float=.2
    steady: bool=False
    gate_boost: float=1.
    def __post_init__(self):
        number(self.rate_hz,20,200,'Pulse rate Hz');number(self.clone_gain,0,.5,'Clone amplitude')
        number(self.gate_boost,1,6,'Mix gate boost')
        require(type(self.steady) is bool,'Expected steady control switch')

@dataclass(frozen=True)
class PulseBowedModel(BowedContactModel):
    pulse: PulseResponse=field(default_factory=PulseResponse)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.pulse,PulseResponse),'Expected pulse response')
    @classmethod
    def from_contact(cls,seed,pulse):
        require(type(seed) is BowedContactModel,'Expected frozen contact seed')
        return cls(**{f.name:getattr(seed,f.name) for f in datafields(BowedContactModel)},pulse=pulse)
    def payload(self):return dict(super().payload(),format='submediant.bowed-pulse-copy')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'pulse model')
        require(d['format']=='submediant.bowed-pulse-copy','Unsupported pulse format')
        p=d.pop('pulse');p.setdefault('gate_boost',1.);fields(p,tuple(PulseResponse.__dataclass_fields__),'pulse response')
        d['format']='submediant.bowed-contact-model'
        return cls.from_contact(BowedContactModel.parse(canonical_json(d)),PulseResponse(**p))

class PulseEnvelope:
    implementation_id='submediant.gesture-gated-tremolo-copy-v2'
    def cycle(self,response,frames):
        if response.steady:return np.full(len(frames),.5)
        return .5+.5*np.cos(2*np.pi*response.rate_hz*frames/RATE)
    def gate(self,n,frames,response=None):
        if n.bow.excitation is not Excitation.ARCO or n.gesture is None:return np.zeros(len(frames))
        g=n.gesture
        edge=smoothstep((frames-g.start)/120)*smoothstep((g.stop-frames)/120)
        value=np.clip(g.contact.values(frames)-1,0,1)
        if response is not None and response.gate_boost!=1:
            value=response.gate_boost*value/(1+(response.gate_boost-1)*value)
        return value*edge

class PulseHarmonicSource(BowedContactSource):
    def __init__(self,definition,string,options,pulse):
        super().__init__(definition,string,options);self.pulse=pulse
    def process_block(self,notes,inputs,block,state):
        original=super().process_block(notes,inputs,block,state).outputs['out']
        response=self.definition.model.pulse
        if response.clone_gain==0:return DeviceAudio({'out':original},{})
        out=original.copy()
        # Per-string post-morph drive. Stored coefficients stay unmodulated;
        # passive body/tails and the independent contact-noise source are untouched.
        for span in self.excitation_spans(state.notes,block):
            gate=self.pulse.gate(span.note,span.frames,response)
            out[span.indices]+=original[span.indices]*response.clone_gain*gate*self.pulse.cycle(response,span.frames)
        return DeviceAudio({'out':out},{})

class PulseHarmonicFactory(BowedContactFactory):
    def __init__(self,options:ContinuousBowedOptions,pulse:PulseEnvelope):
        super().__init__(options);self.pulse=pulse
    @property
    def implementation_id(self):return 'submediant.bowed-pulse-harmonics-v1:'+identity(self.options)+':'+self.pulse.implementation_id
    def create(self,definition,string):
        if isinstance(definition.model,PulseBowedModel):return PulseHarmonicSource(definition,string,self.options,self.pulse)
        return super().create(definition,string)

class PulseBowedConfig(BowedContactConfig):
    """Compose opt-in additive tremolo copy of pitched string drive, before passive resonance.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_pulse_envelope_class()``: ``PulseEnvelope``.
        * ``get_bowed_harmonic_factory_class()``: ``PulseHarmonicFactory``."""
    def get_pulse_envelope_class(self):return PulseEnvelope
    def get_bowed_harmonic_factory_class(self):return PulseHarmonicFactory
    def configure(self):
        super().configure();self.register(PulseEnvelope,self.get_pulse_envelope_class(),singleton=True)
