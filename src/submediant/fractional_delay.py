"""Finite bandlimited propagation with declared latency and bounded convolution.

The 65-tap Kaiser sinc is qualified through 11 kHz at 24 kHz. Its 32-sample
latency is algorithmic, not acoustic distance; sidelobes precede its main lobe.
"""
import math
import numpy as np
from .audio_component import AudioComponent,DeviceAudio,InputHistory
from .component_model import require,number,RATE
from .equipment_blocks import convolve
from .propagation_profile import BANDLIMITED_TAPS,BANDLIMITED_LATENCY,BANDLIMITED_BETA,propagation_tail


def bandlimited_kernel(fraction):
    number(fraction,0,1,'fractional delay');require(fraction<1,'Fraction must be below one')
    if fraction==0:
        result=np.zeros(BANDLIMITED_TAPS);result[BANDLIMITED_LATENCY]=1
    else:
        n=np.arange(BANDLIMITED_TAPS)
        result=np.sinc(n-BANDLIMITED_LATENCY-fraction)*np.kaiser(BANDLIMITED_TAPS,BANDLIMITED_BETA)
        result/=result.sum()
    result.flags.writeable=False
    return result


class _ShiftedWindow:
    def __init__(self,window,offset):self.window,self.offset=window,offset
    def read(self,start,stop):return self.window.read(start-self.offset,stop-self.offset)


class BandlimitedArrivalAudio(AudioComponent):
    """One emitter's LTI path sum; only individual fractional kernels normalize."""
    def __init__(self,paths,pattern):
        from .microphone_model import MicrophoneArrival,MicrophonePattern
        from .room_capture_model import PropagationPath
        require(isinstance(paths,(tuple,list)) and 0<len(paths)<=63 and all(isinstance(p,(MicrophoneArrival,PropagationPath)) for p in paths),'Invalid propagation path budget')
        require(isinstance(pattern,MicrophonePattern),'Expected polar pattern')
        extent=max(propagation_tail(p.delay_frames,'2') for p in paths)
        require(extent<=RATE+BANDLIMITED_TAPS-1,'Propagation IR storage budget exceeded')
        kernel=np.zeros(extent+1)
        for path in paths:
            delay=path.delay_frames;whole=math.floor(delay)
            taps=bandlimited_kernel(delay-whole)*path.amplitude(pattern)
            kernel[whole:whole+BANDLIMITED_TAPS]+=taps
        support=np.flatnonzero(kernel)
        self.silent=not len(support)
        self.offset=int(support[0]) if len(support) else 0
        self.kernel=kernel[self.offset:int(support[-1])+1].copy() if len(support) else np.zeros(1)
        self.kernel.flags.writeable=False
    def input_history(self):return (InputHistory('in',self.offset+len(self.kernel)-1),)
    def process(self,notes,inputs,frames):
        out=np.zeros(frames);source=inputs['in']
        support=np.flatnonzero(source)
        if len(support) and not self.silent:
            first,last=int(support[0]),int(support[-1])+1
            if len(self.kernel)<=512:response=np.convolve(source[first:last],self.kernel)
            else:
                from scipy.signal import fftconvolve
                response=fftconvolve(source[first:last],self.kernel)
            start=first+self.offset;count=max(0,min(len(response),frames-start))
            if count:out[start:start+count]=response[:count]
        return DeviceAudio({'out':out},{})
    def process_block(self,notes,inputs,block,state):
        values=np.zeros(block.frames) if self.silent else convolve(_ShiftedWindow(inputs['in'],self.offset),self.kernel,block)
        return DeviceAudio({'out':values},{})
