"""Qualified propagation transparency, independently checked phase and support."""
from dataclasses import replace
import math
from pathlib import Path
import tempfile
import unittest
import numpy as np
from submediant.component_model import RATE
from submediant.equipment_model import Endpoint
from submediant.microphone_model import MicrophonePattern
from submediant.fractional_delay import bandlimited_kernel, BandlimitedArrivalAudio
from submediant.propagation_profile import propagation_tail, propagation_latency
from submediant.room_capture_model import PropagationPath,RoomSourceCapture
from test_recording_stereo import recording_definition,recording_session


class BandlimitedCaptureTests(unittest.TestCase):
    def test_dense_magnitude_phase_qualification_and_nyquist_guard(self):
        frequencies=np.linspace(0,11000,2049);w=2*np.pi*frequencies/RATE
        transform=np.exp(-1j*np.outer(w,np.arange(65)))
        fractions=tuple(np.linspace(0,1,33,endpoint=False))+(1e-12,.5,1-1e-12)
        for fraction in fractions:
            with self.subTest(fraction=fraction):
                kernel=bandlimited_kernel(float(fraction));response=transform@kernel
                self.assertLess(np.max(np.abs(20*np.log10(np.abs(response)))),.01)
                self.assertLess(np.max(np.abs(np.angle(response*np.exp(1j*w*(32+fraction))))),.001)
                self.assertAlmostEqual(kernel.sum(),1,places=14)
        # Nyquist is deliberately outside the qualified band. A real half-sample
        # interpolation cannot have the ideal complex phase there.
        h=bandlimited_kernel(.5)
        self.assertLess(abs(np.sum(h*(-1.)**np.arange(65))),.1)
        self.assertEqual(propagation_latency('2'),32)

    def test_integer_delay_and_independent_multipath_impulse_oracle(self):
        paths=(PropagationPath(1.001,0,1,(0,)*6,(0,)*3),
               PropagationPath(2.003,180,.6,(1,0,0,0,0,0),(-1,0,0)),
               PropagationPath(2.003,0,.60000001,(0,1,0,0,0,0),(1,0,0)))
        source=np.zeros(29);source[3]=.3;source[24]=-.2
        frames=len(source)+max(propagation_tail(p.delay_frames,'2') for p in paths)
        actual=BandlimitedArrivalAudio(paths,MicrophonePattern.FIGURE_EIGHT).process((),{'in':source},frames).outputs['out']
        expected=np.zeros(frames)
        # Independent scalar sinc and Kaiser formula, no kernel helper reuse.
        for p in paths:
            whole=math.floor(p.delay_frames);fraction=p.delay_frames-whole
            taps=[]
            for n in range(65):
                x=n-32-fraction
                sinc=math.sin(math.pi*x)/(math.pi*x) if x else 1.
                window=float(np.i0(8.6*math.sqrt(max(0,1-((n-32)/32)**2)))/np.i0(8.6))
                taps.append(sinc*window)
            taps=np.asarray(taps);taps/=sum(taps)
            for i,value in enumerate(source):
                expected[i+whole:i+whole+65]+=value*p.amplitude(MicrophonePattern.FIGURE_EIGHT)*taps
        np.testing.assert_allclose(actual,expected,atol=2e-15,rtol=0)
        self.assertTrue(np.all(actual[:math.floor(paths[0].delay_frames)+3]==0))
        integer=bandlimited_kernel(0.)
        np.testing.assert_array_equal(integer,np.eye(1,65,32)[0])
        self.assertEqual(propagation_tail(100.,'2'),164)
        from submediant.audio_component import BlockOptions
        streamed=np.concatenate([r.outputs['out'] for r in BandlimitedArrivalAudio(paths,MicrophonePattern.FIGURE_EIGHT).audio_blocks((),{'in':source},frames,BlockOptions(1))])
        np.testing.assert_allclose(streamed,expected,atol=2e-12,rtol=0)

    def test_package_timing_is_validated_before_mix_execution(self):
        import json
        from test_production_packages import inputs,Config
        from submediant.production import ProductionPackage
        from submediant.production_storage import read_package,write_json
        from submediant.production_audio import file_hash
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=inputs(root);studio=json.loads(source['studio'].read_text())
            for d in studio['devices']:
                if d['kind']=='microphone':d['modelVersion']='2'
            write_json(source['studio'],studio)
            package=ProductionPackage(root/'package',Config);package.initialize('timed',**source)
            recipe,manifest=read_package(package.path)
            snapshot=next(s for s in recipe.inputs if s.role=='capture-timing');path=package.path/snapshot.path
            timing=json.loads(path.read_text())
            self.assertEqual({t['algorithmicLatencyFrames'] for t in timing['tracks']},{32})
            self.assertTrue(package.verify()['recipeValid'])
            timing['tracks'][0]['algorithmicLatencyFrames']=0;write_json(path,timing)
            # Even coherently rehashed metadata cannot silently misalign tracks.
            recipe=replace(recipe,inputs=tuple(replace(s,sha256=file_hash(path)) if s==snapshot else s for s in recipe.inputs))
            manifest=replace(manifest,capture_recipe_id=recipe.capture_recipe_id)
            write_json(package.path/'production.json',recipe.to_dict());write_json(package.path/'manifest.json',manifest.to_dict())
            with self.assertRaisesRegex(ValueError,'latency disagrees'):package.build()

    def test_legacy_package_without_timing_remains_verifiable_under_changed_runtime(self):
        from test_production_packages import inputs,Config
        from submediant.production import ProductionPackage
        from submediant.production_storage import read_package,write_json,package_path
        from submediant.production_audio import file_hash
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=inputs(root);package=ProductionPackage(root/'package',Config)
            package.initialize('historical',**source);package.build()
            recipe,manifest=read_package(package.path)
            timing=next(s for s in recipe.inputs if s.role=='capture-timing')
            (package.path/timing.path).unlink()
            recipe=replace(recipe,inputs=tuple(s for s in recipe.inputs if s!=timing),runtime_id='0'*64)
            manifest=replace(manifest,capture_recipe_id=recipe.capture_recipe_id)
            write_json(package.path/'production.json',recipe.to_dict());write_json(package.path/'manifest.json',manifest.to_dict())
            files=[package_path(package.path,s.path) for s in recipe.inputs]+[package_path(package.path,a.path) for a in manifest.artifacts]
            files+=[package.path/'production.json',package.path/'manifest.json']
            before={str(p):file_hash(p) for p in files}
            status=package.verify();self.assertTrue(status['complete']);self.assertFalse(status['runtimeCompatible'])
            with self.assertRaisesRegex(ValueError,'runtime unavailable or changed'):package.build()
            self.assertEqual(before,{str(p):file_hash(p) for p in files})

    def test_legacy_definition_pcm_and_normalized_component_pins(self):
        import json
        from hashlib import sha256
        from submediant.component_model import identity,Presentation,SignalRef
        from submediant.microphone_model import MicrophoneDefinition,MicrophoneArrival
        from submediant.microphone_dsp import MicrophoneFactory
        cases=json.loads((Path(__file__).parent/'fixtures/acoustic-delay-v1.json').read_text())['cases']
        self.assertEqual(len(cases),2)
        arrivals=(MicrophoneArrival('near',Endpoint('a','out'),1,0),MicrophoneArrival('far',Endpoint('b','out'),2,180))
        for case in cases:
            with self.subTest(case=case['id']):
                d=MicrophoneDefinition('mic','Microphone',arrivals=arrivals,pattern=MicrophonePattern.FIGURE_EIGHT,
                    low_cut_hz=case['lowCutHz'],high_cut_hz=case['highCutHz'])
                self.assertEqual(d.model_version,'1')
                self.assertEqual(identity(d),case['definitionId'])
                component=d.component;elements={e.id:e for e in component.panel.elements}
                # REC-05 deliberately changes the visible root surface. Check
                # that exact delta before normalizing it back for the historical
                # pin; do not repin the fixture or rebuild any old graph fields.
                self.assertEqual(set(elements),{'pattern','out','processing_latency','arrival-0','arrival-1','response'})
                self.assertEqual(elements['out'].signal,SignalRef(('mic',),'out'))
                self.assertEqual(elements['processing_latency'].value,'0 samples')
                self.assertTrue(component.exposed_interface_only)
                self.assertIs(component.children_presentation,Presentation.COMPACT)
                self.assertIsNotNone(component.arrangement)
                original_surface=replace(component,
                    panel=replace(component.panel,elements=(elements['pattern'],elements['out'])),
                    arrangement=None,children_presentation=Presentation.STANDARD,exposed_interface_only=False)
                self.assertEqual(identity(original_surface),case['componentId'])
                self.assertEqual(d.tail_frames,case['tailFrames']);self.assertEqual(MicrophoneFactory.implementation_id,case['implementation'])
                source=np.zeros(1024);source[3]=.1
                actual=MicrophoneFactory().create(d).process((),{'near':source,'far':source},1024).outputs['out']
                self.assertEqual(sha256(actual.astype('<f8').tobytes()).hexdigest(),case['floatSha256'])

    def test_aggregated_room_paths_block_parity_and_factory_injection(self):
        from submediant.room_capture import RoomCaptureConfig
        from submediant.room_capture_dsp import BandlimitedRoomMicrophoneFactory
        from test_room_capture import scene
        from submediant import EquipmentStudioConfig
        from submediant.audio_component import BlockOptions
        base=recording_definition()
        base=replace(base,devices=tuple(replace(d,model_version='2',pattern=MicrophonePattern.FIGURE_EIGHT) if hasattr(d,'arrivals') else d for d in base.devices))
        d=RoomCaptureConfig().compile(base,scene(.3,2))
        expected=recording_session(d).render()
        class Factory(BandlimitedRoomMicrophoneFactory):
            implementation_id='test.bandlimited-room'
            calls=[]
            def create(self,d):self.calls.append(d.id);return super().create(d)
        for size in (127,2048):
            class Config(EquipmentStudioConfig):
                def get_block_options(self):return BlockOptions(size)
                def get_bandlimited_room_microphone_factory_class(self):return Factory
            with self.subTest(size=size),tempfile.TemporaryDirectory() as tmp:
                with recording_session(d,Config).export(Path(tmp)/'master.wav') as actual:
                    self.assertEqual(actual.wav,expected.wav);self.assertNotEqual(actual.render_id,expected.render_id)
                    for ref in expected.signals:np.testing.assert_allclose(actual.signals[ref][:],expected.signals[ref],atol=2e-12,rtol=0)
        self.assertEqual(set(Factory.calls),{'mic-a','mic-b'})

    def test_latency_policy_and_awkward_block_capture(self):
        d=recording_definition()
        only_one=replace(d.devices[2],model_version='2')
        with self.assertRaisesRegex(ValueError,'latenc'):
            replace(d,devices=tuple(only_one if x.id==only_one.id else x for x in d.devices))
        d=replace(d,devices=tuple(replace(x,model_version='2') if hasattr(x,'arrivals') else x for x in d.devices))
        from submediant.equipment_model import Connection
        with self.assertRaisesRegex(ValueError,'latency alignment'):
            replace(d,connections=(*d.connections,Connection(Endpoint('a','out'),Endpoint('mix','a'))))
        expected=recording_session(d).render()
        from submediant import EquipmentStudioConfig
        from submediant.audio_component import BlockOptions
        for size in (31,257,2048):
            class Config(EquipmentStudioConfig):
                def get_block_options(self):return BlockOptions(size)
            with self.subTest(size=size),tempfile.TemporaryDirectory() as tmp:
                with recording_session(d,Config).export(Path(tmp)/'master.wav') as actual:
                    self.assertEqual(actual.wav,expected.wav)
                    for ref in expected.signals:np.testing.assert_allclose(actual.signals[ref][:],expected.signals[ref],atol=2e-12,rtol=0)


if __name__=='__main__':unittest.main()
