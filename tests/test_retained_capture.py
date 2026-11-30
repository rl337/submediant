"""Room/microphone passes consume saved audio with zero source execution."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant.source_takes import SourceTakePackage
from submediant.source_capture import RetainedCapturePackage,RecordedSignalCapture
from submediant.component_model import SignalRef
from submediant.equipment_model import Endpoint
from submediant.production_storage import package_path,read_json,write_json
from submediant.production_audio import file_hash
from test_production_packages import inputs


class RetainedCaptureTests(unittest.TestCase):
    def test_direct_recapture_matches_live_and_di_alignment_without_source_execution(self):
        from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
        from submediant.performance_execution import PerformanceRenderer
        from submediant.equipment_dsp import GuitarFactory,AmplifierFactory
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root);studio=read_json(paths['studio'])
            for d in studio['devices']:
                if d['kind']=='microphone':d['modelVersion']='2'
            write_json(paths['studio'],studio)
            take=SourceTakePackage(root/'take');take_recipe=take.initialize('take',**paths,direct_inputs=(Endpoint('a','out'),));take_manifest=take.build()
            with EquipmentStudio(EquipmentStudioDefinition.load(paths['studio'])).session(MusicalSong.load(paths['song']),PerformanceBinding.load(paths['binding'])).export(root/'live.wav') as live:
                expected={ref:live.signals[ref][:] for ref in (SignalRef(('mic-a',),'out'),SignalRef(('mic-b',),'out'),SignalRef(('mix',),'left'),SignalRef(('mix',),'right'))}
            capture=RetainedCapturePackage(root/'capture');recipe=capture.initialize('capture',source_take=take.path,studio=paths['studio'])
            with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source renderer called')),patch.object(GuitarFactory,'create',side_effect=AssertionError('source factory called')),patch.object(AmplifierFactory,'create',side_effect=AssertionError('amp factory called')):
                manifest=capture.build(source_take=take.path)
            self.assertTrue(capture.verify()['complete'])
            for id_ in ('mic-a','mic-b'):
                a=next(a for a in manifest.artifacts if a.role=='capture' and a.subject==id_)
                np.testing.assert_allclose(np.load(package_path(capture.path,a.path)),expected[SignalRef((id_,),'out')],atol=2e-12,rtol=0)
            mixed=next(a for a in manifest.artifacts if a.role=='mix');pcm=np.load(package_path(capture.path,mixed.path))
            for channel,side in enumerate(('left','right')):np.testing.assert_allclose(pcm[:,channel],expected[SignalRef(('mix',),side)],atol=2e-12,rtol=0)
            di=next(t for t in recipe.tracks if t.role=='di');self.assertEqual(di.alignment_frames,32)
            source=next(s for s in take_recipe.stems if s.role.value=='di');a=next(a for a in take_manifest.artifacts if a.id==source.id)
            original=np.load(package_path(take.path,a.path));artifact=next(a for a in manifest.artifacts if a.subject==di.id)
            aligned=np.load(package_path(capture.path,artifact.path));np.testing.assert_array_equal(aligned[:32],0)
            np.testing.assert_array_equal(aligned[32:],original)
            hashes={a.id:a.sha256 for a in manifest.artifacts};take_hashes={a.path:file_hash(package_path(take.path,a.path)) for a in take_manifest.artifacts}
            capture.clean()
            with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source renderer called')):
                rebuilt=capture.build(source_take=take.path)
            self.assertEqual(hashes,{a.id:a.sha256 for a in rebuilt.artifacts})
            self.assertEqual(take_hashes,{a.path:file_hash(package_path(take.path,a.path)) for a in take_manifest.artifacts})
            alternative=replace(recipe.mixes[0],id='alternative',levels=(.3,1))
            capture.add_mix(alternative)
            with patch.object(RecordedSignalCapture,'render',side_effect=AssertionError('recapture ran')):capture.build()
            self.assertTrue(capture.verify()['complete'])

    def test_wrong_take_corruption_and_source_definition_changes_fail(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root)
            take=SourceTakePackage(root/'take');take.initialize('take',**paths);take.build()
            capture=RetainedCapturePackage(root/'capture');capture.initialize('capture',source_take=take.path,studio=paths['studio'])
            other=SourceTakePackage(root/'other');other.initialize('other',**paths);other.build()
            with self.assertRaisesRegex(ValueError,'Wrong source-take'):capture.build(source_take=other.path)
            changed=read_json(paths['studio']);changed['devices'][0]['neckVolume']=3
            changed_path=root/'changed.json';write_json(changed_path,changed)
            with self.assertRaisesRegex(ValueError,'changes recorded source definitions'):RetainedCapturePackage(root/'bad').initialize('bad',source_take=take.path,studio=changed_path)
    def test_geometric_arrangement_reuses_same_take_in_new_process_path(self):
        from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
        from submediant.room_capture import RoomScene,ShoeboxRoom,Point3,RoomSurface,SourcePosition,MicrophonePosition,RoomCaptureConfig
        from submediant.room_capture_model import RoomMicrophoneDefinition
        from submediant.performance_execution import PerformanceRenderer
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root);take=SourceTakePackage(root/'take');take.initialize('take',**paths);take.build()
            scene=RoomScene('different',ShoeboxRoom(Point3(8,12,6),tuple(RoomSurface('Wall',.2) for _ in range(6))),
                (SourcePosition(Endpoint('a','out'),Point3(2,3,2)),),
                (MicrophonePosition('mic-a',Point3(3,3,2),Point3(-1,0,0)),MicrophonePosition('mic-b',Point3(4,4,2),Point3(-1,0,0))),2,'Test authored geometry')
            compiled=RoomCaptureConfig().compile(EquipmentStudioDefinition.load(paths['studio']),scene)
            data=read_json(paths['studio']);data['version']=3
            mics={d.id:d for d in compiled.devices if isinstance(d,RoomMicrophoneDefinition)}
            data['devices']=[{**d,**mics[d['id']].capture_fields()} if d['id'] in mics else d for d in data['devices']]
            data['emitters']=[dict(source=[e.source.device,e.source.port],room=e.room) for e in compiled.emitters]
            arrangement=root/'geometric.json';write_json(arrangement,data)
            package=RetainedCapturePackage(root/'room-pass');package.initialize('room-pass',source_take=take.path,studio=arrangement)
            with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source rerendered')):manifest=package.build(source_take=take.path)
            with EquipmentStudio(EquipmentStudioDefinition.load(arrangement)).session(MusicalSong.load(paths['song']),PerformanceBinding.load(paths['binding'])).export(root/'geometric-live.wav') as reference:
                for id_ in ('mic-a','mic-b'):
                    a=next(a for a in manifest.artifacts if a.role=='capture' and a.subject==id_)
                    np.testing.assert_allclose(np.load(package_path(package.path,a.path)),reference.signals[SignalRef((id_,),'out')][:],atol=2e-12,rtol=0)

    def test_authored_close_overhead_kit_retains_separate_emissions(self):
        from submediant import EquipmentStudioDefinition
        from submediant.room_capture import RoomScene,RoomCaptureConfig
        from submediant.performance_execution import PerformanceRenderer
        from submediant.production_storage import write_json
        from submediant.room_capture_model import RoomMicrophoneDefinition
        repo=Path(__file__).resolve().parents[1]
        template_path=repo/'studios/drum-kit-close-overhead.equipment.json'
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);data=read_json(repo/'examples/performance/drum-kit-close-overhead.song.json')
            data['durationFrames']=24000*3
            data['parts'][0]['events']=[e for e in data['parts'][0]['events'] if e['frame']<data['durationFrames']]
            song=root/'song.json';write_json(song,data)
            take=SourceTakePackage(root/'take');recipe=take.initialize('separate-kit',song=song,studio=template_path,binding=repo/'examples/performance/drum-kit-close-overhead.binding.json')
            kit=[s for s in recipe.stems if s.signal.path==('drums',)]
            self.assertEqual(len(kit),8);self.assertNotIn('out',{s.signal.port for s in kit})
            take.build();template=EquipmentStudioDefinition.load(template_path)
            for name in ('rickshaw-stop','abbey-road-studio-two'):
                with self.subTest(room=name):
                    scene=RoomScene.load(repo/'studios/rooms'/(name+'-drum-close-overhead.room.json'))
                    compiled=RoomCaptureConfig().compile(template,scene)
                    document=read_json(template_path);document['version']=3
                    mics={d.id:d for d in compiled.devices if isinstance(d,RoomMicrophoneDefinition)}
                    document['devices']=[{**d,**mics[d['id']].capture_fields()} if d['id'] in mics else d for d in document['devices']]
                    document['emitters']=[dict(source=[e.source.device,e.source.port],room=e.room) for e in compiled.emitters]
                    arrangement=root/(name+'.json');write_json(arrangement,document)
                    capture=RetainedCapturePackage(root/name);captured=capture.initialize(name,source_take=take.path,studio=arrangement)
                    self.assertEqual(len(captured.tracks),4)
                    self.assertEqual({len(m.arrivals) for m in mics.values()},{8})
                    with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source rerendered')):capture.build(source_take=take.path)
                    self.assertTrue(capture.verify()['complete'])
