"""Opt-in experimental modal leaf on Submediant's bounded AudioComponent contract.

This is not registered in EquipmentFactories and does not change studio defaults.
It consumes only compiled coefficients and typed strikes, never reference audio.
"""
from dataclasses import dataclass
import math
import numpy as np
from pyiv import Config, get_injector

from .audio_component import AudioComponent, DeviceAudio, BlockOptions
from .component_model import RATE,MAX_FRAMES,identifier,integer,number,require,identity
from .xylophone_compiler import CompiledXylophone


@dataclass(frozen=True)
class BarStrike:
    id: str
    frame: int
    target: str
    strength: float
    position: float
    mallet: str
    def __post_init__(self):
        identifier(self.id);identifier(self.target);identifier(self.mallet)
        integer(self.frame,0,MAX_FRAMES-1,'strike frame')
        number(self.strength,0,1,'strike strength');number(self.position,0,1,'strike position')


def shape_weight(beta,position):
    """Squared displacement of a free-free beam, normalized by endpoint 2."""
    sigma=(math.cosh(beta)-math.cos(beta))/(math.sinh(beta)-math.sin(beta))
    x=beta*position
    shape=(math.cosh(x)+math.cos(x)-sigma*(math.sinh(x)+math.sin(x)))/2
    return min(1.,shape*shape)


def mode_amplitude(model,bar,event,mode):
    # Both contacts are explicit authored approximations, not measured mallets.
    contact=.000035 if event.mallet=='hard' else .0001
    ratio=mode.frequency_hz/bar.modes[0].frequency_hz
    return (model.level*event.strength*mode.gain*shape_weight(mode.beta,event.position)
            *math.exp(-.5*(2*math.pi*mode.frequency_hz*contact)**2)
            *event.strength**(.4*(ratio-1)/ratio))


def preflight(model,events,frames):
    integer(frames,1,MAX_FRAMES+4*RATE,'render duration')
    require(isinstance(events,(list,tuple)) and len(events)<=4096 and all(isinstance(e,BarStrike) for e in events),
            'Expected at most 4096 typed strikes')
    require(len({e.id for e in events})==len(events),'Duplicate strike ID')
    bars={b.id:b for b in model.bars};relations={(r.source,r.target) for r in model.spec.relations}
    edges=[]
    for event in events:
        require(event.target in bars,'Unknown strike target')
        require(event.mallet in ('hard','soft') and (event.mallet,event.target) in relations,'Unsupported mallet/strike relationship')
        end=event.frame+bars[event.target].frames
        require(end<=frames,'Render would truncate a natural bar tail')
        edges.extend(((event.frame,1),(end,-1)))
    active=0
    for _,delta in sorted(edges):
        active+=delta;require(active<=32,'Xylophone polyphony exceeds 32 rings')
    # Stable authored order for simultaneous strikes.
    return tuple(sorted(events,key=lambda e:e.frame))


def checked(values):
    require(np.isfinite(values).all(),'Nonfinite xylophone waveform')
    require(np.max(np.abs(values),initial=0)<=1,'Xylophone exceeds headroom; lower instance level')
    return values


class XylophoneAudio(AudioComponent):
    def __init__(self,model):
        require(isinstance(model,CompiledXylophone),'Expected compiled xylophone')
        require(set(model.spec.mallets)<= {'hard','soft'},'Runtime supports hard/soft mallets only')
        self.model=model;self.bars={b.id:b for b in model.bars}

    def block_state(self,events,frames): return {'events':preflight(self.model,events,frames)}

    def process_block(self,events,inputs,block,state):
        require(not inputs,'Xylophone generator has no audio inputs')
        out=np.zeros(block.frames)
        for event in state['events']:
            bar=self.bars[event.target]
            left=max(block.start,event.frame);right=min(block.end,event.frame+bar.frames)
            if right<=left: continue
            ages=np.arange(left-event.frame,right-event.frame)
            time=ages/RATE
            # Absolute event age makes phase, attack and cutoff independent of block size.
            fade=np.minimum(1,(bar.frames-1-ages)/max(1,math.ceil(bar.frames*.05)-1))
            attack=1-np.exp(-time/(.0003 if event.mallet=='hard' else .001))
            hit=np.zeros(len(ages))
            for mode in bar.modes:
                values=np.sin(2*np.pi*mode.frequency_hz*time)*np.exp(-np.log(1000)*time/mode.t60_seconds)
                values*=attack*fade*mode_amplitude(self.model,bar,event,mode)
                hit+=values
            out[left-block.start:right-block.start]+=hit
        return DeviceAudio({'out':checked(out)},{})

    def process(self,events,inputs,frames):
        """Independent whole-array oracle for short acceptance fixtures only."""
        require(not inputs,'Xylophone generator has no audio inputs')
        events=preflight(self.model,events,frames);out=np.zeros(frames)
        for event in events:
            bar=self.bars[event.target];ages=np.arange(bar.frames);t=ages/RATE
            taper=np.minimum(1,(bar.frames-1-ages)/max(1,math.ceil(bar.frames*.05)-1))
            onset=1-np.exp(-t/(.0003 if event.mallet=='hard' else .001))
            hit=np.zeros(bar.frames)
            for mode in bar.modes:
                wave=np.sin(2*np.pi*mode.frequency_hz*t)*np.exp(-np.log(1000)*t/mode.t60_seconds)
                wave*=onset*taper*mode_amplitude(self.model,bar,event,mode)
                hit+=wave
            out[event.frame:event.frame+bar.frames]+=hit
        return DeviceAudio({'out':checked(out)},{})


class XylophoneVoiceFactory:
    implementation_id='submediant.experimental-finite-damped-sine-v1'
    def create(self,model): return XylophoneAudio(model)


class XylophoneSession:
    def __init__(self,model: CompiledXylophone,voices: XylophoneVoiceFactory,options: BlockOptions):
        self.model,self.voices,self.options=model,voices,options
        require(isinstance(voices.implementation_id,str) and bool(voices.implementation_id),'Missing xylophone implementation identity')
        self.identity=identity((model.identity,voices.implementation_id,'mono-s16le-24000-ties-even-v1'))
    def blocks(self,events,authored_frames):
        frames=self.model.frames_for(events,authored_frames)
        return self.voices.create(self.model).audio_blocks(events,{},frames,self.options)
    def render(self,events,authored_frames):
        """Short audition helper; normal file rendering consumes blocks()."""
        return np.concatenate([b.outputs['out'] for b in self.blocks(events,authored_frames)])


class XylophoneConfig(Config):
    """Compose opt-in experimental modal leaf on submediant's bounded audiocomponent contract.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_voice_factory_class()``: ``XylophoneVoiceFactory``.
        * ``get_block_options()``: ``BlockOptions()``."""
    def __init__(self,model): self.model=model;super().__init__()
    def get_voice_factory_class(self): return XylophoneVoiceFactory
    def get_block_options(self): return BlockOptions()
    def configure(self):
        super().configure()
        self.register_instance(CompiledXylophone,self.model)
        self.register_instance(BlockOptions,self.get_block_options())
        self.register(XylophoneVoiceFactory,self.get_voice_factory_class(),singleton=True)
        self.register(XylophoneSession,XylophoneSession,singleton=True)


def xylophone_session(model,config_type=XylophoneConfig):
    require(isinstance(config_type,type) and issubclass(config_type,XylophoneConfig),'Expected xylophone Config class')
    return get_injector(config_type(model)).inject(XylophoneSession)
