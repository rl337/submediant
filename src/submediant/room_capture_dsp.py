"""Bounded per-emitter multipath capture with a shared microphone capsule filter."""
import math
import numpy as np
from .audio_component import AudioComponent, DeviceAudio, InputHistory
from .microphone_dsp import AcousticArrivalAudio, MicrophoneResponseAudio
from .equipment_dsp import CompositeAudioComponent, SumAudio


class RoomArrivalAudio(AudioComponent):
    def __init__(self,capture,pattern):
        self.paths=tuple(AcousticArrivalAudio(p,pattern) for p in capture.paths)
    def input_history(self):
        return (InputHistory('in',max(math.ceil(p.arrival.delay_frames) for p in self.paths)),)
    def process(self,notes,inputs,frames):
        out=np.zeros(frames)
        for p in self.paths:out+=p.process(notes,inputs,frames).outputs['out']
        return DeviceAudio({'out':out},{})
    def process_block(self,notes,inputs,block,state):
        out=np.zeros(block.frames)
        for p in self.paths:out+=p.process_block(notes,inputs,block,state).outputs['out']
        return DeviceAudio({'out':out},{})


class RoomMicrophoneFactory:
    implementation_id='submediant.compiled-room-microphone-v1'
    def create(self,definition):
        children={a.id:RoomArrivalAudio(a,definition.pattern) for a in definition.arrivals}
        children.update(sum=SumAudio(),capsule=MicrophoneResponseAudio(definition))
        return CompositeAudioComponent(definition.component,children)


class BandlimitedRoomMicrophoneFactory:
    implementation_id='submediant.bandlimited-room-microphone-v2'
    def create(self,definition):
        from .fractional_delay import BandlimitedArrivalAudio
        children={a.id:BandlimitedArrivalAudio(a.paths,definition.pattern) for a in definition.arrivals}
        children.update(sum=SumAudio(),capsule=MicrophoneResponseAudio(definition))
        return CompositeAudioComponent(definition.component,children)


class BandedRoomMicrophoneFactory:
    implementation_id='submediant.banded-room-microphone-v3'
    def create(self,definition):
        from .room_field_dsp import RoomFieldArrivalAudio
        children={a.id:RoomFieldArrivalAudio(a,definition.pattern) for a in definition.arrivals}
        children.update(sum=SumAudio(),capsule=MicrophoneResponseAudio(definition))
        return CompositeAudioComponent(definition.component,children)
