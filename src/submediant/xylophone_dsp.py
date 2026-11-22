"""Bounded procedural-response preparation and native block playback."""
from dataclasses import dataclass
from hashlib import sha256
import struct
import numpy as np
from .audio_component import AudioComponent,DeviceAudio
from .component_model import require,integer
from .studio_instruments import RecipeRenderer
from .xylophone_equipment import XylophoneDefinition


@dataclass(frozen=True)
class XylophonePreparationOptions:
    max_samples: int=600000
    max_work: int=12000000
    def __post_init__(self):
        integer(self.max_samples,1,600000,'xylophone preparation samples')
        integer(self.max_work,1,12000000,'xylophone preparation work')


class XylophoneKernelProvider:
    implementation_id='submediant.pinned-xylophone-kernels-v1'
    def __init__(self,renderer: RecipeRenderer,options: XylophonePreparationOptions):
        self.renderer,self.options=renderer,options
    def plan(self,definition,notes):
        definition.validate_events(notes)
        hits=tuple(definition.profile.hit(p,definition.mallet) for p in sorted({n.pitch for n in notes}))
        require(sum(h.frames for h in hits)<=self.options.max_samples and sum(h.work for h in hits)<=self.options.max_work,
                'Xylophone aggregate preparation budget exceeded')
        return hits
    def prepare(self,hits):
        kernels={}
        try:
            for hit in hits:
                samples=self.renderer.render(hit.recipe)
                require(samples.shape==(hit.frames,) and samples.dtype.kind in 'iu','Invalid prepared response')
                require(np.max(np.abs(samples),initial=0)<32767,'Prepared response clips')
                payload=samples.astype('<i2').tobytes()
                header=struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(payload),b'WAVE',b'fmt ',16,1,1,24000,48000,2,16,b'data',len(payload))
                require(sha256(header+payload).hexdigest()==hit.wav_sha256,'Prepared xylophone response pin mismatch')
                kernels[hit.pitch]=np.frombuffer((samples.astype(np.float64)/32767).tobytes(),dtype=np.float64)
            return kernels
        except BaseException:
            kernels.clear()
            raise


class XylophoneBarBank(AudioComponent):
    def __init__(self,definition,provider):self.definition,self.provider=definition,provider
    def validate_events(self,notes):self.provider.plan(self.definition,notes)
    def block_state(self,notes,frames):
        hits=self.provider.plan(self.definition,notes)
        ordered=tuple(sorted(notes,key=lambda n:(n.start_frame,n.pitch,n.id)))
        require(all(n.start_frame+self.definition.profile.hit(n.pitch,self.definition.mallet).frames<=frames for n in ordered),
                'Xylophone output would truncate a natural ring')
        return dict(notes=ordered,kernels=self.provider.prepare(hits))
    def process(self,notes,inputs,frames):
        """Independent whole-array oracle; normal export uses process_block."""
        require(not inputs,'Xylophone has no audio inputs')
        state=self.block_state(notes,frames)
        try:
            outputs={f'bar-{p}':np.zeros(frames) for p in self.definition.pitches}
            level=self.definition.level.as_dsp_float()
            for n in state['notes']:
                kernel=state['kernels'][n.pitch]
                outputs[f'bar-{n.pitch}'][n.start_frame:n.start_frame+len(kernel)]+=kernel*(n.velocity*level)
            outputs['out']=sum(outputs.values())
            require(np.isfinite(outputs['out']).all() and np.max(np.abs(outputs['out']),initial=0)<=1,'Xylophone exceeds headroom')
            return DeviceAudio(outputs,{})
        finally:self.release_block_state(state)
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Xylophone has no audio inputs')
        outputs={f'bar-{p}':np.zeros(block.frames) for p in self.definition.pitches}
        level=self.definition.level.as_dsp_float()
        for n in state['notes']:
            kernel=state['kernels'][n.pitch]
            first=max(block.start,n.start_frame);last=min(block.end,n.start_frame+len(kernel))
            if last>first:
                outputs[f'bar-{n.pitch}'][first-block.start:last-block.start]+=kernel[first-n.start_frame:last-n.start_frame]*(n.velocity*level)
        outputs['out']=sum(outputs.values())
        require(np.isfinite(outputs['out']).all() and np.max(np.abs(outputs['out']),initial=0)<=1,'Xylophone exceeds headroom')
        return DeviceAudio(outputs,{})


class XylophoneFactory:
    implementation_id='submediant.native-fitted-xylophone-v1'
    def __init__(self,provider: XylophoneKernelProvider):self.provider=provider
    def implementation_identity(self):return (self.implementation_id,self.provider.implementation_id)
    def create(self,definition):
        from .equipment_dsp import CompositeAudioComponent
        require(isinstance(definition,XylophoneDefinition),'Expected xylophone definition')
        return CompositeAudioComponent(definition.component,{'bars':XylophoneBarBank(definition,self.provider)})
