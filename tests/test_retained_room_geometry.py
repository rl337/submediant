"""Geometry-only captures retain full-studio compilation and strict inventories."""
from dataclasses import replace
import unittest
from submediant.component_model import identity
from submediant.equipment_model import Endpoint
from submediant.microphone_model import MicrophoneDefinition
from submediant.room_capture import RoomCaptureCompiler,RoomCaptureConfig,RoomScene
from submediant.room_capture_model import RoomMicrophoneDefinition
from test_room_capture import scene
from test_recording_stereo import recording_definition

class RetainedRoomGeometryTests(unittest.TestCase):
    def test_geometry_only_matches_full_compilation_for_both_profiles(self):
        template=recording_definition();mics=tuple(m for m in template.devices if isinstance(m,MicrophoneDefinition))
        from submediant.room_acoustics import RoomAcoustics
        acoustics=RoomAcoustics(((.45,.7,.85),)*6,(.25,)*6,0.,(8,20,35),.3,.1)
        for order,field in ((0,None),(2,None),(2,acoustics)):
            with self.subTest(order=order,field=field is not None):
                s=replace(scene(order=order),acoustics=field)
                expected=tuple(m for m in RoomCaptureConfig().compile(template,s).devices if isinstance(m,RoomMicrophoneDefinition))
                actual=RoomCaptureConfig().compile_microphones(list(mics),s)
                self.assertEqual(actual,expected);self.assertEqual(identity(actual),identity(expected))

    def test_missing_unknown_duplicate_compiled_and_excess_inventory_rejected(self):
        template=recording_definition();mics=tuple(m for m in template.devices if isinstance(m,MicrophoneDefinition));s=scene()
        unknown=replace(mics[0],arrivals=(replace(mics[0].arrivals[0],source=Endpoint('unknown','out')),mics[0].arrivals[1]))
        compiled=RoomCaptureConfig().compile_microphones(mics,s)
        cases=((),mics[:1],(mics[0],mics[0]),(unknown,mics[1]),compiled,(object(),mics[1]),mics*13)
        for i,value in enumerate(cases):
            with self.subTest(case=i),self.assertRaises(ValueError):RoomCaptureConfig().compile_microphones(value,s)
        missing=replace(mics[0],arrivals=mics[0].arrivals[:1])
        with self.assertRaises(ValueError):RoomCaptureConfig().compile_microphones((missing,mics[1]),s)

    def test_total_arrival_budget_rejects_otherwise_valid_large_inventory(self):
        from submediant.room_capture import SourcePosition,MicrophonePosition,Point3
        from submediant.microphone_model import MicrophoneArrival
        sources=tuple(SourcePosition(Endpoint('saved-'+str(i),'out'),Point3(2,3,2)) for i in range(12))
        poses=tuple(MicrophonePosition('receiver-'+str(i),Point3(3,3,2),Point3(-1,0,0)) for i in range(12))
        mics=tuple(MicrophoneDefinition(p.id,p.id,arrivals=tuple(MicrophoneArrival(s.source.device,s.source,1,0) for s in sources)) for p in poses)
        large=replace(scene(),sources=sources,microphones=poses)
        with self.assertRaisesRegex(ValueError,'budget'):RoomCaptureConfig().compile_microphones(mics,large)

    def test_injected_compiler_is_used_by_both_entry_points(self):
        class Alternate(RoomCaptureCompiler):implementation_id='test.retained-geometry'
        class Config(RoomCaptureConfig):
            def get_compiler_class(self):return Alternate
        d=recording_definition();mics=tuple(m for m in d.devices if isinstance(m,MicrophoneDefinition));s=scene()
        actual=Config().compile_microphones(mics,s)
        self.assertTrue(all(m.compiler_id==Alternate.implementation_id for m in actual))
        self.assertEqual(actual,tuple(m for m in Config().compile(d,s).devices if isinstance(m,RoomMicrophoneDefinition)))

if __name__=='__main__':unittest.main()
