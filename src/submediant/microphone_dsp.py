"""Causal, bounded direct-path capture with signed polar gains and finite response."""
import math
import numpy as np
from .audio_component import AudioComponent, DeviceAudio, InputHistory
from .component_model import RATE
from .equipment_blocks import convolve
from .equipment_dsp import CompositeAudioComponent, SumAudio


class AcousticArrivalAudio(AudioComponent):
    def __init__(self,arrival,pattern):self.arrival,self.gain=arrival,arrival.amplitude(pattern)
    def input_history(self):return (InputHistory('in',math.ceil(self.arrival.delay_frames)),)
    def process(self,notes,inputs,frames):
        delay=self.arrival.delay_frames;whole=math.floor(delay);fraction=delay-whole
        source=inputs['in'];out=np.zeros(frames)
        for offset,gain in ((whole,1-fraction),(whole+1,fraction)):
            count=max(0,min(len(source),frames-offset))
            if count:out[offset:offset+count]+=source[:count]*gain
        return DeviceAudio({'out':out*self.gain},{})
    def process_block(self,notes,inputs,block,state):
        delay=self.arrival.delay_frames;whole=math.floor(delay);fraction=delay-whole
        out=inputs['in'].read(block.start-whole,block.end-whole)*(1-fraction)
        if fraction:out=out+inputs['in'].read(block.start-whole-1,block.end-whole-1)*fraction
        return DeviceAudio({'out':out*self.gain},{})


def microphone_kernel(d):
    kernels=[]
    low,high=d.low_cut_hz.as_int(),d.high_cut_hz.as_dsp_float()
    if low:
        a=np.exp(-2*np.pi*low/RATE)
        kernel=-(1-a)*a**np.arange(d.filter_frames);kernel[0]+=1
        kernel[-1]-=kernel.sum()  # Explicit finite DC rejection.
        kernels.append(kernel)
    if high:
        b=np.exp(-2*np.pi*high/RATE)
        kernel=(1-b)*b**np.arange(d.filter_frames);kernel/=kernel.sum()
        kernels.append(kernel)
    result=np.array([1.])
    for kernel in kernels:result=np.convolve(result,kernel)
    return result*d.sensitivity.as_dsp_float()


class MicrophoneResponseAudio(AudioComponent):
    def __init__(self,definition):self.definition=definition;self.kernel=microphone_kernel(definition)
    def input_history(self):return (InputHistory('in',len(self.kernel)-1),)
    def process(self,notes,inputs,frames):
        return DeviceAudio({'out':np.convolve(inputs['in'],self.kernel)[:frames]},{})
    def process_block(self,notes,inputs,block,state):
        return DeviceAudio({'out':convolve(inputs['in'],self.kernel,block)},{})


class MicrophoneFactory:
    implementation_id='submediant.authored-direct-microphone-v1'
    def create(self,definition):
        children={a.id:AcousticArrivalAudio(a,definition.pattern) for a in definition.arrivals}
        children.update(sum=SumAudio(),capsule=MicrophoneResponseAudio(definition))
        return CompositeAudioComponent(definition.component,children)


class BandlimitedMicrophoneFactory:
    implementation_id='submediant.bandlimited-direct-microphone-v2'
    def create(self,definition):
        from .fractional_delay import BandlimitedArrivalAudio
        children={a.id:BandlimitedArrivalAudio((a,),definition.pattern) for a in definition.arrivals}
        children.update(sum=SumAudio(),capsule=MicrophoneResponseAudio(definition))
        return CompositeAudioComponent(definition.component,children)
