"""Run from the checkout with PYTHONPATH=src:tests, one BLAS thread."""
from hashlib import sha256
from dataclasses import fields, is_dataclass
import json
import numpy as np
from pyiv import get_injector
from submediant.component_model import identity
from submediant.equipment_studio import EquipmentStudioConfig, EquipmentStudio
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_dsp import BowedBodyFactory
from submediant.luthier_body_response import BodyResponseOptions, BodyResponseRuntimeConfig, ResponseMode
from submediant.luthier_hollow_body import CavityProxy, HollowBodyOptions, HollowBodyRuntimeConfig
from submediant.luthier_body_feed import BodyFeedOptions, FeedBodyFactory
from submediant.marimba_dsp import MarimbaFactory, MarimbaKernelProvider
from submediant.xylophone_dsp import XylophoneFactory
from submediant.audio_component import BlockOptions
import test_marimba_equipment as marimba
import test_xylophone_equipment as xylo


def fingerprint(x):
    if isinstance(x, np.ndarray):
        return [str(x.dtype), x.shape, sha256(x.tobytes()).hexdigest()]
    if isinstance(x, (tuple, list)):
        return [fingerprint(y) for y in x]
    if isinstance(x, dict):
        return {k: fingerprint(v) for k,v in x.items()}
    if is_dataclass(x):
        return [type(x).__qualname__, [fingerprint(getattr(x,f.name)) for f in fields(x)]]
    return x


class Reduced(BodyResponseRuntimeConfig):
    def get_body_response_options(self):
        return BodyResponseOptions(1.3,(ResponseMode(512.,.05,-.17),ResponseMode(870.,.13,.2)))


class Hollow(HollowBodyRuntimeConfig):
    def get_hollow_body_options(self):
        return HollowBodyOptions(Reduced(*marimba.fixture()).get_body_response_options(), .8, CavityProxy(), .2)


from submediant.luthier_geometry_body import GeometryBodyRuntimeConfig, GeometryBodyOptions, CoupledBodyGeometry, GeometryBodyCompiler

class Geometry(GeometryBodyRuntimeConfig):
    def get_geometry_body_options(self):
        return GeometryBodyOptions(compiled=GeometryBodyCompiler().compile(CoupledBodyGeometry())[0],mix=.5)

class Dry(EquipmentStudioConfig):
    def get_bowed_body_factory_class(self): return FeedBodyFactory
    def configure(self):
        super().configure()
        self.register_instance(BodyFeedOptions, BodyFeedOptions(None,.75))


def body(config, size):
    d=CelloDefinition('c','Cello')
    factory=get_injector(config(*marimba.fixture())).inject(BowedBodyFactory)
    b=factory.create(d)
    x=np.random.default_rng(31).normal(0,.03,4800)
    state=b.block_state((),len(x))
    values=[]
    for offset in range(0,len(x),size):
        y=b.apply(x[offset:offset+size],state)
        values.append((fingerprint(y),fingerprint(np.rint(np.clip(y,-1,1)*32767).astype("<i2")),fingerprint(state)))
    state.close()
    return [identity(d),factory.implementation_id, fingerprint((b.feed,b.filters,getattr(b,'extra',()),getattr(b,'cavity_sos',()))),values,fingerprint(state)]


class LocalKernels(MarimbaKernelProvider):
    implementation_id="local-float-audit"
    def prepare(self,definition,pins):
        return {p.pitch:self.renderer.render(definition.profile.response(p.pitch)) for p in pins}

def bars(fixture, factory, size):
    class Partition(EquipmentStudioConfig):
        def get_marimba_kernel_provider_class(self): return LocalKernels
        def get_block_options(self): return BlockOptions(size)
    song,studio,binding=fixture()
    session=EquipmentStudio(studio,Partition).session(song,binding)
    maker=get_injector(Partition(song,studio,binding)).inject(factory)
    bank=maker.create(studio.devices[0]).children['bars']
    state=bank.block_state(song.parts[0].notes, session.plan.output_frames)
    keys=identity(state['notes']),fingerprint(state['kernels'])
    bank.release_block_state(state)
    with session.renderer.render(song,studio,binding,session.plan,spool=True) as r:
        return [identity(studio),maker.implementation_identity(),keys,len(state),r.render_id,r.wav_sha256]


if __name__=='__main__':
    output={}
    for size in (65536,509,1021):
        for config in (EquipmentStudioConfig, Reduced, Hollow, Geometry, Dry):
            output[config.__name__+str(size)]=body(config,size)
        for module,factory in ((xylo,XylophoneFactory),(marimba,MarimbaFactory)):
            output[factory.__name__+str(size)]=bars(module.fixture,factory,size)
    print(json.dumps(output,sort_keys=True))
