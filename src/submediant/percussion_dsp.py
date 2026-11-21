"""Procedural membrane, wire and inharmonic-plate excitation with local state."""
from dataclasses import replace
from .audio_component import AudioComponent,InputHistory
from . import percussion_blocks as blocks
import numpy as np
from .component_model import RATE,require
from .equipment_dsp import CompositeAudioComponent,DeviceAudio,random_for,SumAudio
from .percussion_legacy import *


def strikes(events,piece): return tuple(e for e in events if isinstance(e,DrumStrike) and e.piece==piece)

def tapered_decay(size,seconds):
    t=np.arange(size,dtype=float)/RATE
    envelope=np.exp(-np.log(1000)*t/seconds)
    natural=max(2,int(seconds*RATE+.5));fade=max(2,int(natural*.05))
    envelope*=np.clip((natural-1-np.arange(size))/max(1,fade-1),0,1)
    return t,envelope


class MembraneAudio(AudioComponent):
    process_block=blocks.membrane
    def __init__(self,piece,seed): self.piece,self.seed=piece,seed
    def process(self,events,inputs,frames):
        p=self.piece;d=p.body;out=np.zeros(frames)
        for e in strikes(events,p.id):
            size=min(p.tail_frames,frames-e.frame);t,envelope=tapered_decay(size,d.decay.as_dsp_float())
            phase=2*np.pi*d.tuning.as_dsp_float()*(t+d.pitch_drop.as_dsp_float()*.025*(1-np.exp(-t/.025)))
            body=sum(gain*np.sin(phase*ratio)*np.exp(-t*(ratio-1)*7) for ratio,gain in ((1,.75),(1.59,.14),(2.14,.07),(2.65,.03)))
            noise=random_for(self.seed,p.id+':'+e.id+':head').uniform(-1,1,size)
            transient=noise*d.attack.as_dsp_float()*np.exp(-t/.004)
            out[e.frame:e.frame+size]+=p.level.as_dsp_float()*e.velocity*(body*(1-np.exp(-t/.0005))+transient)*envelope
        return DeviceAudio({'out':out},{})


class WireAudio(AudioComponent):
    process_block=blocks.wires
    def input_history(self): return (InputHistory('in',23),)
    def __init__(self,piece,seed): self.piece,self.seed=piece,seed
    def process(self,events,inputs,frames):
        p=self.piece;noise_out=np.zeros(frames);head=inputs['in']
        excitation=np.sqrt(np.convolve(np.abs(head),np.ones(24)/24)[:frames])
        for e in strikes(events,p.id):
            size=min(int(p.wires.decay.as_dsp_float()*RATE+.5),frames-e.frame)
            t,envelope=tapered_decay(size,p.wires.decay.as_dsp_float())
            noise=random_for(self.seed,p.id+':'+e.id+':wires').uniform(-1,1,size)
            noise=noise-np.convolve(noise,np.ones(5)/5)[:size]
            noise_out[e.frame:e.frame+size]+=noise*envelope*(1-np.exp(-t/.0007))*p.wires.gain.as_dsp_float()*e.velocity*excitation[e.frame:e.frame+size]
        return DeviceAudio({'out':head+noise_out,'noise':noise_out},{})


class CymbalAudio(AudioComponent):
    process_block=blocks.cymbal
    def __init__(self,piece,seed,ratio=1,gain=1): self.piece,self.seed,self.ratio,self.gain=piece,seed,ratio,gain
    def process(self,events,inputs,frames):
        p=self.piece;out=np.zeros(frames);local=tuple(e for e in events if e.piece==p.id)
        for e in strikes(local,p.id):
            profile=next(v for v in p.excitations if v.zone is e.zone)
            span=cymbal_voice_span(p,e,local);seconds=span.seconds
            size=min(span.frames,frames-e.frame)
            stop=span.choke_frame if span.choke_frame is not None else e.frame+size
            t,envelope=tapered_decay(size,seconds)
            if stop<e.frame+size:
                offset=stop-e.frame;release=min(p.choke_frames,size-offset)
                envelope[offset:offset+release]*=.5*(1+np.cos(np.linspace(0,np.pi,release)))
                envelope[offset+release:]=0
            rng=random_for(self.seed,p.id+':'+e.id+':'+str(self.ratio))
            signal=np.zeros(size)
            ratios=(.68,1,1.31,1.53,1.87,2.13,2.42,2.73,3.05,3.44,3.81,4.21,4.67,5.14,5.63,6.17,6.8,7.51)
            for i,ratio in enumerate(ratios):
                frequency=p.tuning.as_dsp_float()*self.ratio*ratio
                if frequency>=RATE*.49: continue
                balance=profile.bell.as_dsp_float() if i<5 else 1-profile.bell.as_dsp_float()*.7
                signal+=.2/(i+3)**.9*balance*np.sin(2*np.pi*frequency*t+rng.uniform(0,2*np.pi))*np.exp(-t*ratio*1.2)
            noise=rng.uniform(-1,1,size);noise=noise-np.convolve(noise,np.ones(3)/3)[:size]
            signal+=noise*profile.wash.as_dsp_float()*.18
            signal*=envelope*(1-np.exp(-t/.0007))*e.velocity*p.level.as_dsp_float()*self.gain
            out[e.frame:e.frame+size]+=signal
        return DeviceAudio({'out':out},{})


class KitBus(AudioComponent):
    def process_block(self,events,inputs,block,state): return DeviceAudio({'out':inputs['in'].current()*self.gain},{})
    def __init__(self,gain): self.gain=gain.as_dsp_float()
    def process(self,events,inputs,frames): return DeviceAudio({'out':inputs['in']*self.gain},{})


def create_kit_audio(definition):
    children={}
    for piece in definition.pieces:
        component=next(c for c in definition.component.children if c.id==piece.id)
        if isinstance(piece,SnareDefinition):
            child=CompositeAudioComponent(component,{'head':MembraneAudio(piece,definition.seed),'wires':WireAudio(piece,definition.seed)})
        elif isinstance(piece,DrumDefinition): child=CompositeAudioComponent(component,{'head':MembraneAudio(piece,definition.seed)})
        elif isinstance(piece,HiHatDefinition):
            child=CompositeAudioComponent(component,{'top':CymbalAudio(piece,definition.seed,1,.65),'bottom':CymbalAudio(piece,definition.seed,piece.bottom_ratio.as_dsp_float(),.35),'sum':SumAudio()})
        else: child=CymbalAudio(piece,definition.seed)
        children[piece.id]=child
    bank=next(c for c in definition.component.children if c.id=='outputs')
    children['outputs']=CompositeAudioComponent(bank,{id_:KitBus(definition.level) for id_ in ('aggregate',*(f'piece-{i+1}' for i in range(len(definition.pieces))))})
    return CompositeAudioComponent(definition.component,children)
