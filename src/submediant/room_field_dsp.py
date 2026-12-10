"""Finite, deterministic banded image and diffuse room capture."""
import math
import numpy as np
from scipy.signal import fftconvolve, firwin

from .audio_component import AudioComponent, DeviceAudio, InputHistory
from .component_model import RATE
from .fractional_delay import bandlimited_kernel
from .propagation_profile import ROOM_BAND_TAPS, ROOM_FIELD_LATENCY
from .room_capture_model import room_field_extent


def crossovers():
    # Complementary linear-phase filters. Equal gains reconstruct the
    # original pressure impulse apart from the declared latency.
    low = firwin(ROOM_BAND_TAPS, 350, fs=RATE)
    high_cut = firwin(ROOM_BAND_TAPS, 2400, fs=RATE)
    impulse = np.zeros(ROOM_BAND_TAPS)
    impulse[(ROOM_BAND_TAPS-1)//2] = 1
    return np.array((low, high_cut-low, impulse-high_cut))


def diffuse_field(length, delay_frames, decay, gain, common_seed, receiver_seed, filters):
    if not gain or delay_frames >= length:
        return np.zeros(length)
    count = length-delay_frames
    age = np.arange(count)/RATE
    common = np.random.default_rng(common_seed).standard_normal(count+ROOM_BAND_TAPS-1)
    receiver = np.random.default_rng(receiver_seed).standard_normal(len(common))
    noise = .65*common + math.sqrt(1-.65**2)*receiver
    rise = -np.expm1(-age/.018)
    field = np.zeros(length)
    normal_age = np.arange(RATE)/RATE
    norm = np.linalg.norm(-np.expm1(-normal_age/.018)*np.exp(-math.log(1000)*normal_age/.9))
    for band, t60 in zip(filters,decay):
        colored = fftconvolve(noise,band,mode='valid')
        # Gain refers to diffuse impulse energy before the source's spectrum.
        envelope = rise*np.exp(-math.log(1000)*age/t60)
        field[delay_frames:] += gain*colored*envelope/norm
    fade = min(count,RATE//40)
    field[-fade:] *= np.linspace(1.,0.,fade)
    return field


def room_kernel(arrival, pattern):
    field = arrival.field
    extent = room_field_extent(arrival)
    kernel = np.zeros(extent+1)
    filters = crossovers()
    for path,gains in zip(arrival.paths,field.path_bands):
        delay = path.delay_frames
        start = math.floor(delay)
        spectrum = np.array(gains) @ filters
        taps = np.convolve(bandlimited_kernel(delay-start),spectrum)
        scale = pattern.response(path.angle_degrees)/max(.25,path.distance_m)
        kernel[start:start+len(taps)] += scale*taps
    direct = round(arrival.paths[0].delay_frames)+ROOM_FIELD_LATENCY
    # An isotropic late field reaches a directional mic from all angles.
    rms_pattern = math.sqrt(sum(pattern.response(float(a))**2 for a in
                           np.degrees(np.arccos(np.linspace(-1,1,41))))/41)
    kernel += diffuse_field(len(kernel),direct+round(field.mix_seconds*RATE),
                            field.decay_seconds,field.gain*rms_pattern,
                            field.common_seed,field.receiver_seed,filters)
    space = field.coupled_space
    if space:
        kernel += diffuse_field(len(kernel),direct+round(space.delay_seconds*RATE),space.decay_seconds,
                                space.gain*rms_pattern,field.common_seed ^ 481,field.receiver_seed ^ 913,filters)
    if field.modes and direct<len(kernel):
        age = np.arange(len(kernel)-direct)/RATE
        fade = min(len(age),RATE//40)
        for hz,t60,gain in field.modes:
            tail = gain*rms_pattern*np.sin(2*np.pi*hz*age)*np.exp(-math.log(1000)*age/t60)
            tail /= max(1.,math.sqrt(t60*RATE/12))
            tail[-fade:] *= np.linspace(1.,0.,fade)
            kernel[direct:] += tail
    return kernel


class RoomFieldArrivalAudio(AudioComponent):
    """Bounded overlap-save convolution for an extended per-source room response."""
    def __init__(self, arrival, pattern):
        response = room_kernel(arrival,pattern)
        support = np.flatnonzero(response)
        self.offset = int(support[0]) if len(support) else 0
        self.kernel = response[self.offset:int(support[-1])+1].copy() if len(support) else np.zeros(1)
        self.silent = not len(support)
        self.kernel.flags.writeable = False

    def input_history(self):
        return (InputHistory('in',self.offset+len(self.kernel)-1),)

    def process(self,notes,inputs,frames):
        source = inputs['in']
        out = np.zeros(frames)
        support = np.flatnonzero(source)
        if len(support) and not self.silent:
            first,last = int(support[0]),int(support[-1])+1
            wet = fftconvolve(source[first:last],self.kernel)
            start = first+self.offset
            count = max(0,min(frames-start,len(wet)))
            out[start:start+count] = wet[:count]
        return DeviceAudio({'out':out},{})

    def process_block(self,notes,inputs,block,state):
        tail = len(self.kernel)-1
        samples = np.concatenate(tuple(inputs['in'].iter_chunks(
            block.start-tail-self.offset,block.end-self.offset)))
        if self.silent or not np.any(samples):
            return DeviceAudio({'out':np.zeros(block.frames)},{})
        # Discard the first tail samples, where circular aliasing can occur.
        from scipy.fft import next_fast_len
        size = next_fast_len(len(samples),real=True)
        if state.get('size') != size:
            state['size'] = size
            state['response'] = np.fft.rfft(self.kernel,size)
        response = np.fft.irfft(np.fft.rfft(samples,size)*state['response'],size)[tail:tail+block.frames]
        support = np.r_[0,np.cumsum(samples!=0)]
        out = np.where(support[len(self.kernel):]-support[:-len(self.kernel)]>0,response,0.)
        return DeviceAudio({'out':out},{})
