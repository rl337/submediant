"""Stereo console execution; mono strip arithmetic is shared with legacy consoles."""
from .audio_component import DeviceAudio, AudioComponent
from .equipment_dsp import MixerChannelAudio, Mixer, CompositeAudioComponent


class StereoChannelAudio(MixerChannelAudio):
    def split(self,result):
        mono=result.outputs['out'];d=self.definition
        return DeviceAudio({'out':mono,'left':mono*d.left.as_dsp_float(),'right':mono*d.right.as_dsp_float()},{})
    def process(self,notes,inputs,frames):return self.split(super().process(notes,inputs,frames))
    def process_block(self,notes,inputs,block,state):return self.split(super().process_block(notes,inputs,block,state))


class StereoMixerFactory:
    implementation_id='submediant.independent-lr-console-v1'
    def create(self,definition):
        children={c.id:StereoChannelAudio(c) for c in definition.channels}
        children.update({p+'-bus':StereoMasterBusAudio(definition,p) for p in ('left','right')})
        return CompositeAudioComponent(definition.component,children)


class StereoMasterBusAudio(AudioComponent):
    def __init__(self,definition,side):self.definition,self.side=definition,side
    def scale(self,values):
        d=self.definition
        return DeviceAudio({'out':values*d.gain.as_dsp_float()*getattr(d,self.side).as_dsp_float()},{})
    def process(self,notes,inputs,frames):return self.scale(inputs['in'])
    def process_block(self,notes,inputs,block,state):return self.scale(inputs['in'].current())
