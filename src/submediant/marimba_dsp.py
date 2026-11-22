"""Pinned effective marimba preparation and fresh native block playback."""
from dataclasses import dataclass
from hashlib import sha256
import math
import numpy as np
from .audio_component import AudioComponent,DeviceAudio
from .component_model import require,integer


@dataclass(frozen=True)
class MarimbaPreparationOptions:
    max_samples: int=1800000
    max_work: int=160000000
    max_temporary_cost: int=2000000
    def __post_init__(self):
        for name,hi in (('max_samples',1800000),('max_work',160000000),('max_temporary_cost',2000000)):
            integer(getattr(self,name),1,hi,name)


class MarimbaResponseRenderer:
    implementation_id='submediant.native-marimba-response-adapter-v1'
    def __init__(self):
        from .struck_bar_response import StruckBarRenderer
        self.renderer=StruckBarRenderer()
    def implementation_identity(self):return (self.implementation_id,self.renderer.implementation_id)
    def render(self,response):return self.renderer.render(response).samples


class MarimbaKernelProvider:
    implementation_id='submediant.pinned-marimba-kernels-v1'
    def __init__(self,renderer: MarimbaResponseRenderer,options: MarimbaPreparationOptions):self.renderer,self.options=renderer,options
    def plan(self,definition,notes):
        definition.validate_events(notes)
        pins=tuple(definition.profile.hit(p) for p in sorted({n.pitch for n in notes}))
        # Cost proxies, not a guaranteed NumPy/SciPy allocator/RSS ceiling.
        # Retained canonical kernel samples have a concrete independent bound.
        require(sum(p.frames for p in pins)<=self.options.max_samples and
            sum(p.frames*4*math.ceil(math.log2(2*p.frames)) for p in pins)<=self.options.max_work and
            max((p.frames*20 for p in pins),default=0)<=self.options.max_temporary_cost,'Marimba aggregate preparation budget exceeded')
        return pins
    def prepare(self,definition,pins):
        kernels={}
        try:
            for pin in pins:
                samples=self.renderer.render(definition.profile.response(pin.pitch))
                require(samples.shape==(pin.frames,) and samples.dtype.kind=='f' and np.isfinite(samples).all()
                    and np.max(abs(samples),initial=0)<1,'Invalid prepared marimba response')
                payload=samples.astype('<f8').tobytes()
                if sha256(payload).hexdigest()!=pin.float64le_sha256:
                    import scipy
                    raise ValueError(f'Prepared marimba response pin mismatch: qualified NumPy {definition.profile.numpy_version}/SciPy {definition.profile.scipy_version}; actual NumPy {np.__version__}/SciPy {scipy.__version__}')
                kernels[pin.pitch]=np.frombuffer(payload,dtype='<f8')
            return kernels
        except BaseException:kernels.clear();raise


class MarimbaBarBank(AudioComponent):
    def __init__(self,definition,provider):self.definition,self.provider=definition,provider
    def validate_events(self,notes):self.provider.plan(self.definition,notes)
    def block_state(self,notes,frames):
        pins=self.provider.plan(self.definition,notes)
        ordered=tuple(sorted(notes,key=lambda n:(n.start_frame,n.pitch,n.id)))
        require(all(n.start_frame+self.definition.profile.hit(n.pitch).frames<=frames for n in ordered),'Marimba output would truncate a natural ring')
        return dict(notes=ordered,kernels=self.provider.prepare(self.definition,pins))
    def _window(self,state,first,last):
        outputs={f'bar-{p}':np.zeros(last-first) for p in self.definition.pitches};total=np.zeros(last-first)
        for n in state['notes']:
            kernel=state['kernels'][n.pitch];a=max(first,n.start_frame);b=min(last,n.start_frame+len(kernel))
            if b>a:
                strike=kernel[a-n.start_frame:b-n.start_frame]*n.velocity
                outputs[f'bar-{n.pitch}'][a-first:b-first]+=strike
                total[a-first:b-first]+=strike
        level=self.definition.level.as_dsp_float()
        for values in outputs.values():values*=level
        total*=level;outputs['out']=total
        require(np.isfinite(total).all() and np.max(abs(total),initial=0)<=1,'Marimba exceeds headroom')
        return DeviceAudio(outputs,{})
    def process(self,notes,inputs,frames):
        require(not inputs,'Marimba has no audio inputs');state=self.block_state(notes,frames)
        try:return self._window(state,0,frames)
        finally:self.release_block_state(state)
    def process_block(self,notes,inputs,block,state):
        require(not inputs,'Marimba has no audio inputs');return self._window(state,block.start,block.end)


class MarimbaFactory:
    implementation_id='submediant.native-effective-marimba-v1'
    def __init__(self,provider: MarimbaKernelProvider):self.provider=provider
    def implementation_identity(self):return (self.implementation_id,self.provider.implementation_id,*self.provider.renderer.implementation_identity())
    def create(self,definition):
        from .marimba_equipment import MarimbaDefinition
        from .equipment_dsp import CompositeAudioComponent
        require(isinstance(definition,MarimbaDefinition),'Expected native marimba definition')
        return CompositeAudioComponent(definition.component,{'bars':MarimbaBarBank(definition,self.provider)})
