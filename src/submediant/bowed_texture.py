"""Independent, portable stochastic contact-texture hypotheses for bowed models."""
from dataclasses import dataclass, field, fields as datafields, replace
from enum import Enum
from hashlib import sha256
import numpy as np
from scipy import signal
from .component_model import require, number, integer, identity, RATE
from .instrument_description import fields, parse_json, canonical_json
from .audio_component import ComponentState, AudioBlock, DeviceAudio
from .bowed_contact import BowedContactModel, BowedContactSource, BowedContactFactory, BowedContactConfig
from .bowed_dsp import BowContactNoise, ContactNoiseFactory, OutgoingContact
from .bowed_performance import Excitation

BANDS=((250.,1000.),(1000.,3500.),(3500.,9000.))

class TextureLaw(str,Enum):
    GAUSSIAN='gaussian'
    IMPULSES='impulses'
    MIXTURE='fixed-mixture'

@dataclass(frozen=True)
class ContactTexture:
    law: TextureLaw=TextureLaw.GAUSSIAN
    band_gains: tuple[float,...]=(1.,1.,1.)
    attack_seconds: float=.012
    decay_seconds: float=.06
    event_contrast: float=0.
    impulse_rate_hz: float=240.
    noise_seed: int=337
    def __post_init__(self):
        require(isinstance(self.law,TextureLaw),'Expected typed texture law')
        require(isinstance(self.band_gains,(list,tuple)) and len(self.band_gains)==3,'Expected three contact gains')
        object.__setattr__(self,'band_gains',tuple(self.band_gains))
        for g in self.band_gains:number(g,0,8,'Contact band gain')
        number(self.attack_seconds,.001,.05,'Contact attack time');number(self.decay_seconds,.008,.15,'Contact decay time')
        number(self.event_contrast,0,1,'Additional event contrast');number(self.impulse_rate_hz,40,2000,'Impulse rate')
        integer(self.noise_seed,0,2**31-1,'Texture seed')

@dataclass(frozen=True)
class TextureBowedModel(BowedContactModel):
    texture: ContactTexture=field(default_factory=ContactTexture)
    def __post_init__(self):
        super().__post_init__();require(isinstance(self.texture,ContactTexture),'Expected contact texture')
    @classmethod
    def from_contact(cls,seed,texture):
        require(type(seed) is BowedContactModel,'Expected frozen contact seed')
        return cls(**{f.name:getattr(seed,f.name) for f in datafields(BowedContactModel)},texture=texture)
    def payload(self):return dict(super().payload(),format='submediant.independent-bowed-texture')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'texture model')
        require(d['format']=='submediant.independent-bowed-texture','Unsupported texture format')
        t=d.pop('texture');fields(t,tuple(ContactTexture.__dataclass_fields__),'contact texture');t['law']=TextureLaw(t['law'])
        d['format']='submediant.bowed-contact-model'
        return cls.from_contact(BowedContactModel.parse(canonical_json(d)),ContactTexture(**t))

@dataclass
class TextureState(ComponentState):
    notes: tuple
    rng: object
    filter_states: np.ndarray
    previous: str|None=None
    transition: object=None
    last: object=None
    def close(self):
        self.notes=();self.rng=None;self.filter_states=np.empty((0,2,2));self.transition=None;self.last=None

class TextureCarrier:
    implementation_id='submediant.stochastic-contact-carriers-v1'
    def __init__(self):self.filters=tuple(signal.butter(2,band,btype='bandpass',fs=RATE,output='sos') for band in BANDS)
    def block(self,state,texture,frames):
        # One fixed interleaved draw layout preserves RNG order across block partitions.
        u=state.rng.random((frames,3))
        gaussian=np.sqrt(-2*np.log(np.maximum(u[:,0],np.finfo(float).tiny)))*np.cos(2*np.pi*u[:,1])
        p=texture.impulse_rate_hz/RATE
        impulses=((u[:,2]<p/2).astype(float)-(u[:,2]>=1-p/2).astype(float))/np.sqrt(p)
        if texture.law is TextureLaw.GAUSSIAN:raw=gaussian
        elif texture.law is TextureLaw.IMPULSES:raw=impulses
        else:raw=(gaussian+impulses)/np.sqrt(2.)
        result=np.empty((3,frames))
        for i,sos in enumerate(self.filters):result[i],state.filter_states[i]=signal.sosfilt(sos,raw,zi=state.filter_states[i])
        return result

class TextureContactSource(BowContactNoise):
    def __init__(self,definition,string,carrier):
        super().__init__(definition,string);self.carrier=carrier
    def block_state(self,notes,frames):
        t=self.definition.model.texture
        seed=int.from_bytes(sha256(f'{self.definition.seed}:{t.noise_seed}:{self.string.id}'.encode()).digest()[:8],'little')
        return TextureState(self.selected(notes),np.random.default_rng(seed),np.zeros((3,2,2)))
    def contact_basis_block(self,notes,block,state):
        d=self.definition;t=d.model.texture;carriers=self.carrier.block(state,t,block.frames);envelope=np.zeros(block.frames)
        for s in self.excitation_spans(state.notes,block):
            n=s.note
            if state.previous!=n.id:
                previous=state.last;state.transition=previous if previous and n.incoming_transition and n.incoming_transition.outgoing==previous.note.id else None;state.previous=n.id
            if n.bow.excitation is not Excitation.ARCO:
                state.last=None;continue
            ratio=np.ones(len(s.t))
            if not n.linked_from and t.attack_seconds!=.026:
                old=(-np.expm1(-s.t/.026))**2;new=(-np.expm1(-s.t/t.attack_seconds))**2
                ratio=np.divide(new,old,out=ratio,where=old>0)
            shape=.25+(.3 if n.linked_from else 1)*np.exp(-s.t/t.decay_seconds)
            c=n.gesture.contact.values(s.frames) if n.gesture else np.ones(len(s.t))
            contrast=c*(1+t.event_contrast*(c-1))
            base=s.base_envelope*ratio*shape*n.velocity*d.bite.as_dsp_float()*contrast
            gain=s.envelope*ratio*shape*n.velocity*d.bite.as_dsp_float()*contrast
            transition=state.transition
            if transition and s.frames[0]<n.incoming_transition.stop:
                old_envelope=self.outgoing_envelope(transition.note,s.frames)
                seconds=(n.incoming_transition.stop-n.incoming_transition.start)/RATE
                angle=np.pi/2*np.clip(s.t/seconds,0,1)**2
                arriving=np.where(s.frames<n.incoming_transition.stop,np.sin(angle),1)
                departing=np.where(s.frames<n.incoming_transition.stop,np.cos(angle),0)
                gain=gain*arriving+transition.gain*old_envelope*departing
            envelope[s.indices]+=gain;state.last=OutgoingContact(n,float(base[-1]))
        return carriers*envelope
    def process_block(self,notes,inputs,block,state):
        basis=self.contact_basis_block(notes,block,state);out=np.zeros(block.frames)
        for gain,band in zip(self.definition.model.texture.band_gains,basis):out+=gain*band
        return DeviceAudio({'out':out},{})
    def render_basis(self,notes,frames,block_frames=2048):
        # Offline cache uses the exact production block calculation, including history.
        integer(frames,1,RATE*60,'Basis frame bound');integer(block_frames,1,65536,'Basis block size')
        self.validate_events(notes);state=self.block_state(notes,frames);out=np.empty((3,frames))
        try:
            for start in range(0,frames,block_frames):
                block=AudioBlock(start,min(block_frames,frames-start),frames)
                out[:,start:block.end]=self.contact_basis_block(notes,block,state)
        finally:self.release_block_state(state)
        return out

class TextureHarmonicFactory(BowedContactFactory):
    @property
    def implementation_id(self):return 'submediant.texture-frozen-harmonic-v1:'+identity(self.options)
    def create(self,definition,string):
        if isinstance(definition.model,TextureBowedModel):return BowedContactSource(definition,string,self.options)
        return super().create(definition,string)

class TextureContactFactory(ContactNoiseFactory):
    def __init__(self,carrier:TextureCarrier):self.carrier=carrier
    @property
    def implementation_id(self):return 'submediant.texture-contact-v1:'+self.carrier.implementation_id
    def create(self,definition,string):
        if isinstance(getattr(definition,'model',None),TextureBowedModel):return TextureContactSource(definition,string,self.carrier)
        return super().create(definition,string)

class TextureBowedConfig(BowedContactConfig):
    """Compose independent, portable stochastic contact-texture hypotheses for bowed models.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_texture_carrier_class()``: ``TextureCarrier``.
        * ``get_bowed_harmonic_factory_class()``: ``TextureHarmonicFactory``.
        * ``get_bowed_contact_factory_class()``: ``TextureContactFactory``."""
    def get_texture_carrier_class(self):return TextureCarrier
    def get_bowed_harmonic_factory_class(self):return TextureHarmonicFactory
    def get_bowed_contact_factory_class(self):return TextureContactFactory
    def configure(self):
        super().configure();self.register(TextureCarrier,self.get_texture_carrier_class(),singleton=True)
