"""Free-space paths, real capture replay and unchanged room compatibility."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from submediant.component_model import identity
from submediant.open_space_capture import OpenSpaceScene,OpenSpaceCaptureConfig,OpenSpaceCaptureCompiler
from submediant.room_capture import Point3,RoomCaptureConfig
from submediant.microphone_model import MicrophonePattern
from test_recording_stereo import recording_definition,recording_session
from test_room_capture import scene


def open_scene():
    s=scene(order=0)
    # Negative coordinates intentionally have no enclosing-room interpretation.
    def shifted(p):return replace(p,position=Point3(p.position.x-5,p.position.y-5,p.position.z-5))
    return OpenSpaceScene('open-space',tuple(shifted(p) for p in s.sources),tuple(shifted(p) for p in s.microphones),'Authored free-field test')


class OpenSpaceCaptureTests(unittest.TestCase):
    def test_only_direct_paths_and_expected_distance_delay_polar_gain(self):
        compiled=OpenSpaceCaptureConfig().compile(recording_definition(),open_scene())
        for mic in compiled.devices:
            if not hasattr(mic,'arrivals'):continue
            for arrival in mic.arrivals:
                self.assertEqual(len(arrival.paths),1);self.assertIsNone(arrival.field)
                path=arrival.paths[0]
                self.assertEqual(path.wall_hits,(0,)*6);self.assertEqual(path.reflection_gain,1)
                self.assertAlmostEqual(path.delay_frames,path.distance_m*24000/343)
                self.assertAlmostEqual(path.amplitude(MicrophonePattern.OMNI),1/path.distance_m)
        mic=next(m for m in compiled.devices if m.id=='mic-a')
        self.assertEqual(mic.arrivals[0].paths[0].distance_m,1)
        self.assertEqual(mic.arrivals[0].paths[0].angle_degrees,0)
        self.assertEqual(mic.arrivals[1].paths[0].angle_degrees,180)
        self.assertLess(mic.arrivals[1].paths[0].amplitude(MicrophonePattern.FIGURE_EIGHT),0)

    def test_strict_descriptor_immutability_and_invalid_geometry(self):
        s=open_scene();raw=s.payload();self.assertEqual(s,OpenSpaceScene.from_dict(json.loads(json.dumps(raw))))
        raw['sources'][0]['positionM'][0]=70;self.assertNotEqual(s.payload(),raw)
        for name in ('surfaces','sizeM','reflectionOrder','acoustics'):
            with self.subTest(name=name),self.assertRaises(ValueError):OpenSpaceScene.from_dict(dict(s.payload(),**{name:[]}))
        invalid=(lambda:replace(s,sources=()),lambda:replace(s,microphones=s.microphones*2),
                 lambda:replace(s,sources=(replace(s.sources[0],position=s.microphones[0].position),s.sources[1])),
                 lambda:replace(s,sources=(replace(s.sources[0],forward=Point3(1,0,0),directivity=(1,1,1)),s.sources[1])),
                 lambda:Point3(float('nan'),0,0))
        for i,case in enumerate(invalid):
            with self.subTest(case=i),self.assertRaises(ValueError):case()

    def test_full_recording_matches_zero_reflection_room_and_streamed_output(self):
        d=recording_definition();direct=OpenSpaceCaptureConfig().compile(d,open_scene())
        expected=recording_session(RoomCaptureConfig().compile(d,scene(order=0))).render()
        actual=recording_session(direct).render()
        self.assertEqual(actual.wav,expected.wav)
        self.assertEqual(actual.wav,recording_session(direct).render().wav)
        from submediant import EquipmentStudioConfig
        from submediant.audio_component import BlockOptions
        class Blocks(EquipmentStudioConfig):
            def get_block_options(self):return BlockOptions(127)
        with tempfile.TemporaryDirectory() as tmp:
            with recording_session(direct,Blocks).export(Path(tmp)/'open.wav') as streamed:
                self.assertEqual(streamed.wav,actual.wav)
                for ref in actual.signals:np.testing.assert_allclose(streamed.signals[ref][:],actual.signals[ref],atol=2e-12,rtol=0)
        # This same direct-only response remains different from a reflective room.
        self.assertNotEqual(actual.wav,recording_session(RoomCaptureConfig().compile(d,scene(order=1))).render().wav)

    def test_scene_preset_compiled_interchange_and_both_propagation_profiles(self):
        from submediant import EquipmentStudioDefinition
        from submediant.microphone_model import MicrophoneDefinition
        from scripts.check_room_comparison import compiled_document
        path=Path('studios/session-ensemble.equipment.json')
        raw=json.loads(path.read_text());template=EquipmentStudioDefinition.from_dict(raw)
        compiled=OpenSpaceCaptureConfig().compile(template,OpenSpaceScene.load('studios/spaces/open-space.scene.json'))
        restored=EquipmentStudioDefinition.from_dict(json.loads(json.dumps(compiled_document(raw,compiled))))
        self.assertEqual(identity(compiled),identity(restored))
        for version in ('1','2'):
            with self.subTest(version=version):
                d=recording_definition()
                d=replace(d,devices=tuple(replace(m,model_version=version) if isinstance(m,MicrophoneDefinition) else m for m in d.devices))
                direct=OpenSpaceCaptureConfig().compile(d,open_scene())
                room=RoomCaptureConfig().compile(d,scene(order=0))
                self.assertEqual(recording_session(direct).render().wav,recording_session(room).render().wav)

    def test_explicit_distance_bounds_and_invalid_forward(self):
        s=open_scene()
        for position in (Point3(-100,-100,-100),):
            # Opposite corners exceed the existing one-second propagation budget.
            far=replace(s.sources[0],position=position)
            mic=replace(s.microphones[0],position=Point3(100,100,100))
            with self.assertRaises(ValueError):replace(s,sources=(far,s.sources[1]),microphones=(mic,s.microphones[1]))
        with self.assertRaises(ValueError):replace(s.microphones[0],forward=Point3(0,0,0))
        with self.assertRaises(ValueError):Point3(100.01,0,0)

    def test_injected_compiler_inventory_rejection_and_unchanged_sources(self):
        class Alternate(OpenSpaceCaptureCompiler):implementation_id='test.open-space'
        class Config(OpenSpaceCaptureConfig):
            def get_compiler_class(self):return Alternate
        d=recording_definition();s=open_scene();a=OpenSpaceCaptureConfig().compile(d,s);b=Config().compile(d,s)
        self.assertNotEqual(identity(a),identity(b))
        self.assertEqual(recording_session(a).render().wav,recording_session(b).render().wav)
        self.assertEqual(d,recording_definition())
        for bad in (replace(s,sources=s.sources[:1]),replace(s,microphones=s.microphones[:1])):
            with self.assertRaises(ValueError):OpenSpaceCaptureConfig().compile(d,bad)
        with self.assertRaises(ValueError):OpenSpaceCaptureConfig().compile(a,s)

if __name__=='__main__':unittest.main()
