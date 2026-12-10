"""Analytic geometry, reflected pickup and complete recording execution."""
from dataclasses import replace
from pathlib import Path
import tempfile
import math
import unittest
import numpy as np
from submediant.component_model import RATE, identity
from submediant.equipment_model import Endpoint
from submediant.microphone_model import MicrophonePattern
from submediant.room_capture import (Point3, RoomSurface, ShoeboxRoom, SourcePosition,
    MicrophonePosition, RoomScene, RoomCaptureCompiler, RoomCaptureConfig)
from test_recording_stereo import recording_definition, recording_session


def scene(absorption=0,order=1):
    return RoomScene('test-room',ShoeboxRoom(Point3(8,12,6),tuple(RoomSurface('Wall',absorption) for _ in range(6))),
        (SourcePosition(Endpoint('a','out'),Point3(2,3,2)),SourcePosition(Endpoint('b','out'),Point3(5,3,2))),
        (MicrophonePosition('mic-a',Point3(3,3,2),Point3(-1,0,0)),
         MicrophonePosition('mic-b',Point3(4,3,2),Point3(1,0,0))),order,'Authored test geometry')


class RoomCaptureTests(unittest.TestCase):
    def test_analytic_images_delays_and_absorbing_limit(self):
        for alpha in (0,.75,1):
            with self.subTest(alpha=alpha):
                d=RoomCaptureConfig().compile(recording_definition(),scene(alpha))
                mic=next(v for v in d.devices if v.id=='mic-a')
                paths=mic.arrivals[0].paths
                self.assertEqual(len(paths),7)
                direct=paths[0]
                self.assertEqual((direct.distance_m,direct.angle_degrees,direct.reflection_gain),(1,0,1))
                left=next(p for p in paths if p.wall_hits==(1,0,0,0,0,0))
                self.assertEqual((left.distance_m,left.angle_degrees),(5,0))
                self.assertAlmostEqual(left.reflection_gain,(1-alpha)**.5)
                self.assertAlmostEqual(left.delay_frames,5/343*RATE)
                right=next(p for p in paths if p.wall_hits==(0,1,0,0,0,0))
                self.assertEqual(right.angle_degrees,180)
                if alpha<1:self.assertLess(right.amplitude(MicrophonePattern.FIGURE_EIGHT),0)
                else:self.assertEqual(right.amplitude(MicrophonePattern.FIGURE_EIGHT),0)
                self.assertEqual(d.master_ports,('left','right'))

    def test_wall_changes_preserve_direct_paths_and_source_execution(self):
        compiler=RoomCaptureConfig()
        a=compiler.compile(recording_definition(),scene(0))
        b=compiler.compile(recording_definition(),scene(.8))
        for x,y in zip(a.devices,b.devices):
            if hasattr(x,'arrivals'):
                self.assertNotEqual(identity(x),identity(y))
                self.assertEqual(tuple(c.paths[0] for c in x.arrivals),tuple(c.paths[0] for c in y.arrivals))
            else:self.assertEqual(x,y)
        x=recording_session(a).render();y=recording_session(b).render()
        self.assertNotEqual(x.wav,y.wav)
        for ref in x.signals:
            if ref.path[0] in ('a','b'):np.testing.assert_array_equal(x.signals[ref],y.signals[ref])

    def test_invalid_scene_inventory_and_geometry(self):
        s=scene()
        cases=(lambda:replace(s,sources=s.sources[:1]),lambda:replace(s,microphones=s.microphones[:1]),
               lambda:replace(s,sources=(replace(s.sources[0],position=Point3(0,3,2)),s.sources[1])),
               lambda:replace(s,microphones=(replace(s.microphones[0],forward=Point3(0,0,0)),s.microphones[1])),
               lambda:replace(s,reflection_order=4),lambda:RoomSurface('Wall',float('nan')))
        for i,case in enumerate(cases):
            with self.subTest(case=i),self.assertRaises(ValueError):
                RoomCaptureConfig().compile(recording_definition(),case())

    def test_block_output_tail_and_injected_compiler(self):
        class Alternate(RoomCaptureCompiler):
            implementation_id='test.room-compiler'
        class Config(RoomCaptureConfig):
            def get_compiler_class(self):return Alternate
        d=RoomCaptureConfig().compile(recording_definition(),scene(.3,2))
        changed=Config().compile(recording_definition(),scene(.3,2))
        self.assertNotEqual(identity(d),identity(changed))
        expected=recording_session(d).render()
        self.assertTrue(np.any(expected.pcm))
        from submediant import EquipmentStudioConfig
        from submediant.audio_component import BlockOptions
        for size in (31,257):
            class Blocks(EquipmentStudioConfig):
                def get_block_options(self):return BlockOptions(size)
            with self.subTest(size=size),tempfile.TemporaryDirectory() as tmp:
                with recording_session(d,Blocks).export(Path(tmp)/'out.wav') as actual:
                    self.assertEqual(actual.wav,expected.wav)
                    for ref in expected.signals:
                        np.testing.assert_allclose(actual.signals[ref][:],expected.signals[ref],atol=2e-12,rtol=0)


    def test_zero_reflection_matches_authored_direct_profile(self):
        d=recording_definition()
        geometry={'mic-a':((1,0),(2,180)),'mic-b':((2,180),(1,0))}
        d=replace(d,devices=tuple(replace(m,arrivals=tuple(replace(a,distance_m=distance,angle_degrees=angle)
            for a,(distance,angle) in zip(m.arrivals,geometry[m.id]))) if m.id in geometry else m for m in d.devices))
        expected=recording_session(d).render()
        actual=recording_session(RoomCaptureConfig().compile(d,scene(order=0))).render()
        self.assertEqual(actual.wav,expected.wav)
        for ref in expected.signals:np.testing.assert_allclose(actual.signals[ref],expected.signals[ref],atol=2e-12,rtol=0)

    def test_image_inventory_second_order_direction_and_fractional_tail(self):
        from submediant.room_capture_model import PropagationPath, RoomSourceCapture
        from submediant.room_capture_dsp import RoomArrivalAudio
        for order,count in ((0,1),(1,7),(2,25),(3,63)):
            with self.subTest(order=order):
                d=RoomCaptureConfig().compile(recording_definition(),scene(order=order))
                capture=next(m for m in d.devices if m.id=='mic-a').arrivals[0]
                self.assertEqual(len(capture.paths),count)
                if order>=2:
                    opposite=[p for p in capture.paths if p.wall_hits==(1,1,0,0,0,0)]
                    self.assertEqual(len(opposite),2)
                    self.assertEqual({p.angle_degrees for p in opposite},{0,180})
        path=PropagationPath(1.001,180,1,(0,)*6,(0,)*3)
        capture=RoomSourceCapture('a',Endpoint('a','out'),(path,))
        source=np.array([1.])
        whole=int(np.floor(path.delay_frames));fraction=path.delay_frames-whole
        frames=int(np.ceil(path.delay_frames))+1
        actual=RoomArrivalAudio(capture,MicrophonePattern.FIGURE_EIGHT).process({}, {'in':source},frames).outputs['out']
        expected=np.zeros(frames);expected[whole:whole+2]=np.array([1-fraction,fraction])*(-1/path.distance_m)
        np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-16)
        self.assertNotEqual(actual[-1],0)
        with self.assertRaises(ValueError):replace(path,wall_hits=(1,0,0,0,0,0))

    def test_strict_compiled_interchange_long_paths_and_factory_identity(self):
        from submediant import EquipmentStudioDefinition, EquipmentStudioConfig
        from submediant.room_capture_dsp import RoomMicrophoneFactory
        from scripts.check_room_comparison import compiled_document
        import json
        d=EquipmentStudioDefinition.load('studios/session-ensemble.equipment.json')
        from submediant.room_capture import RoomScene
        compiled=RoomCaptureConfig().compile(d,RoomScene.load('studios/rooms/rickshaw-stop.room.json'))
        raw=compiled_document(json.loads(Path('studios/session-ensemble.equipment.json').read_text()),compiled)
        reloaded=EquipmentStudioDefinition.from_dict(raw)
        self.assertEqual(identity(reloaded),identity(compiled))
        self.assertGreater(max(p.distance_m for m in reloaded.devices if hasattr(m,'arrivals') for a in m.arrivals for p in a.paths),9.99)
        for mutation in ('version','unknown','duplicate'):
            bad=json.loads(json.dumps(raw))
            if mutation=='version':bad['version']=2
            else:
                mic=next(m for m in bad['devices'] if m['kind']=='room-microphone')
                if mutation=='unknown':mic['arrivals'][0]['paths'][0]['unrecognized']=1
                else:mic['arrivals'][0]['paths'].append(mic['arrivals'][0]['paths'][0])
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):EquipmentStudioDefinition.from_dict(bad)
        class Alternate(RoomMicrophoneFactory):
            implementation_id='test.room-microphone'
            calls=[]
            def create(self,d):self.calls.append(d.id);return super().create(d)
        class Config(EquipmentStudioConfig):
            def get_room_microphone_factory_class(self):return Alternate
        small=RoomCaptureConfig().compile(recording_definition(),scene())
        expected=recording_session(small).render();actual=recording_session(small,Config).render()
        self.assertEqual(actual.wav,expected.wav);self.assertNotEqual(actual.render_id,expected.render_id)
        self.assertEqual(set(Alternate.calls),{'mic-a','mic-b'})


    def test_asymmetric_boundaries_mixed_and_repeated_hits(self):
        original=scene(order=3)
        varied=replace(original,room=replace(original.room,surfaces=tuple(RoomSurface('Boundary',a) for a in (.1,.2,.3,.4,.5,.6))))
        d=RoomCaptureConfig().compile(recording_definition(),varied)
        paths=next(m for m in d.devices if m.id=='mic-a').arrivals[0].paths
        cases=(((-1,0,0),math.sqrt(.9)),((1,0,0),math.sqrt(.8)),
               ((-1,0,-1),math.sqrt(.9*.5)),((-3,0,0),.9*math.sqrt(.8)))
        for image,gain in cases:
            with self.subTest(image=image):
                actual=next(p for p in paths if p.image_index==image)
                self.assertAlmostEqual(actual.reflection_gain,gain,places=15)

    def test_resource_rejection_and_failed_export_preserve_destination(self):
        from unittest.mock import patch
        from submediant.equipment_model import RoomDefinition, Reflection, Connection
        from submediant.room_capture_model import PropagationPath
        with self.assertRaises(ValueError):PropagationPath(343.001,0,1,(0,)*6,(0,)*3)
        d=recording_definition();endpoint=Endpoint('delay-3','out')
        delays=tuple(RoomDefinition('delay-'+str(i),'Delay',reflections=(Reflection(RATE,.1),)) for i in (1,2,3))
        devices=tuple(replace(m,arrivals=tuple(replace(a,source=endpoint) if a.source.device=='a' else a for a in m.arrivals))
            if hasattr(m,'arrivals') else m for m in d.devices)+delays
        connections=d.connections+tuple(Connection(Endpoint(source,'out'),Endpoint(target,'in')) for source,target in
            (('a','delay-1'),('delay-1','delay-2'),('delay-2','delay-3')))
        d=replace(d,devices=devices,connections=connections,emitters=tuple(replace(e,source=endpoint) if e.source.device=='a' else e for e in d.emitters))
        s=scene();s=replace(s,sources=(replace(s.sources[0],source=endpoint),s.sources[1]))
        compiled=RoomCaptureConfig().compile(d,s)
        mic=next(m for m in compiled.devices if m.id=='mic-a');capture=mic.arrivals[0]
        excessive=replace(capture,paths=(capture.paths[0],replace(capture.paths[1],distance_m=343)))
        mic=replace(mic,arrivals=(excessive,*mic.arrivals[1:]))
        invalid=replace(compiled,devices=tuple(mic if m.id==mic.id else m for m in compiled.devices))
        with patch('submediant.room_capture_dsp.RoomMicrophoneFactory.create',side_effect=AssertionError('DSP ran')):
            with self.assertRaisesRegex(ValueError,'tail/allocation'):recording_session(invalid)
        small=RoomCaptureConfig().compile(recording_definition(),scene())
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'master.wav';path.write_bytes(b'original')
            with patch('submediant.room_capture_dsp.RoomArrivalAudio.process_block',side_effect=RuntimeError('capture failure')):
                with self.assertRaisesRegex(RuntimeError,'capture failure'):recording_session(small).export(path)
            self.assertEqual(path.read_bytes(),b'original')
            self.assertEqual(list(Path(directory).iterdir()),[path])


if __name__=='__main__':unittest.main()


class BandedRoomTests(unittest.TestCase):
    def profile(self, **kw):
        from submediant.room_acoustics import RoomAcoustics
        return replace(RoomAcoustics(((.45,.7,.85),)*6,(.25,)*6,0.,(8,20,35),.3,.1),**kw)

    def test_versioned_roundtrip_direction_materials_and_coupling(self):
        from submediant import EquipmentStudioDefinition
        from submediant.room_acoustics import CoupledSpace
        from submediant.room_field_dsp import room_kernel
        from scripts.check_room_comparison import compiled_document
        import json
        start = scene(order=1)
        s = replace(start,acoustics=self.profile(coupled_space=CoupledSpace(.15,(.8,.6,.4),.1)),
                    sources=(replace(start.sources[0],forward=Point3(-1,0,0),
                                     directivity=(0.,.4,1.)),start.sources[1]))
        self.assertEqual(s,RoomScene.from_dict(s.payload()))
        template_path = Path('studios/session-ensemble.equipment.json')
        authored = json.loads(template_path.read_text())
        native = RoomScene.load('studios/rooms/abbey-road-studio-two.room.json')
        qualified = RoomCaptureCompiler().compile(EquipmentStudioDefinition.from_dict(authored),native)
        reloaded = EquipmentStudioDefinition.from_dict(json.loads(json.dumps(compiled_document(authored,qualified))))
        self.assertEqual(identity(qualified),identity(reloaded))
        rendered = RoomCaptureCompiler().compile(recording_definition(),s)
        a = next(d for d in rendered.devices if d.id=='mic-a').arrivals[0]
        self.assertEqual(a.field.path_bands[0],(1.,.6,0.))
        self.assertEqual(a.field.coupled_space.delay_seconds,.15)
        self.assertTrue(a.field.modes)
        kernel=room_kernel(a,MicrophonePattern.OMNI)
        self.assertTrue(np.isfinite(kernel).all())
        no_coupling=room_kernel(replace(a,field=replace(a.field,coupled_space=None)),MicrophonePattern.OMNI)
        self.assertGreater(len(kernel),len(no_coupling))
        self.assertTrue(np.any(kernel[len(no_coupling):]!=0))
        occupied = replace(s.acoustics,occupancy=1.)
        self.assertTrue(all(x<y for x,y in zip(occupied.decay(s.room.size.xyz)[:2],
                                              s.acoustics.decay(s.room.size.xyz)[:2])))

    def test_new_capture_retains_tail_and_streams_the_same_pcm(self):
        from submediant import EquipmentStudioConfig
        from submediant.audio_component import BlockOptions
        from submediant.component_model import SignalRef
        s = replace(scene(order=1),acoustics=self.profile())
        d = RoomCaptureCompiler().compile(recording_definition(),s)
        baseline = recording_session(d).render()
        mic = next(x for x in d.devices if x.id=='mic-a')
        self.assertEqual(mic.model_version,'3')
        self.assertEqual(mic.processing_latency_frames,160)
        self.assertTrue(np.any(baseline.signals[SignalRef(('mic-a',),'out')][RATE//4:]!=0))
        class Blocks(EquipmentStudioConfig):
            def get_block_options(self):return BlockOptions(257)
        with tempfile.TemporaryDirectory() as tmp:
            with recording_session(d,Blocks).export(Path(tmp)/'banded.wav') as result:
                self.assertEqual(result.wav,baseline.wav)
                for ref in baseline.signals:
                    np.testing.assert_allclose(result.signals[ref][:],baseline.signals[ref],atol=2e-12,rtol=0)
