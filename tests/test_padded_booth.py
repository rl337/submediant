"""Authored booth treatment changes capture, while retained emissions stay fixed."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from submediant import EquipmentStudioDefinition
from submediant.room_capture import RoomScene,RoomSurface,RoomCaptureConfig
from submediant.room_capture_model import RoomMicrophoneDefinition
from submediant.production_storage import read_json,write_json,package_path
from submediant.production_audio import file_hash
from submediant.source_takes import SourceTakePackage
from submediant.source_capture import RetainedCapturePackage

ROOT=Path(__file__).resolve().parents[1]


class PaddedBoothTests(unittest.TestCase):
    def test_booth_and_reflective_control_reuse_identical_emissions(self):
        studio_path=ROOT/'studios/padded-booth-guitar.equipment.json'
        template=EquipmentStudioDefinition.load(studio_path)
        scene=RoomScene.load(ROOT/'studios/rooms/padded-booth.room.json')
        self.assertEqual(scene.room.size.xyz,(2,2.4,2.4))
        control=replace(scene,id='reflective-booth-control',provenance='Analytic control: same authored booth geometry and placements; all boundary absorption set to zero. No measured room claim.',room=replace(scene.room,surfaces=tuple(RoomSurface(s.label,0) for s in scene.room.surfaces)))
        from submediant.performance_execution import PerformanceRenderer
        from submediant.equipment_dsp import GuitarFactory,AmplifierFactory
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);take=SourceTakePackage(root/'take')
            take.initialize('booth-take',studio=studio_path,song=ROOT/'examples/performance/padded-booth-guitar.song.json',binding=ROOT/'examples/performance/padded-booth-guitar.binding.json')
            saved=take.build();hashes={a.path:a.sha256 for a in saved.artifacts};paths={};outputs=[]
            for arrangement in (scene,control):
                with self.subTest(room=arrangement.id):
                    compiled=RoomCaptureConfig().compile(template,arrangement)
                    mic=next(d for d in compiled.devices if isinstance(d,RoomMicrophoneDefinition))
                    paths[arrangement.id]=mic.arrivals[0].paths
                    document=deepcopy(read_json(studio_path));document['version']=3
                    document['devices']=[{**d,**mic.capture_fields()} if d['id']==mic.id else d for d in document['devices']]
                    document['emitters']=[dict(source=[e.source.device,e.source.port],room=e.room) for e in compiled.emitters]
                    recording_path=root/(arrangement.id+'.json');write_json(recording_path,document)
                    package=RetainedCapturePackage(root/arrangement.id);package.initialize(arrangement.id,source_take=take.path,studio=recording_path)
                    with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source renderer ran')),patch.object(GuitarFactory,'create',side_effect=AssertionError('guitar synthesis ran')),patch.object(AmplifierFactory,'create',side_effect=AssertionError('amp reran')):
                        manifest=package.build(source_take=take.path)
                    self.assertTrue(package.verify()['complete'])
                    outputs.append(next(a.sha256 for a in manifest.artifacts if a.role=='capture'))
            self.assertNotEqual(*outputs)
            padded,hard=paths[scene.id],paths[control.id]
            self.assertEqual(padded[0],hard[0]);self.assertEqual(len(padded),len(hard))
            for a,b in zip(padded[1:],hard[1:]):
                self.assertEqual((a.distance_m,a.angle_degrees,a.image_index),(b.distance_m,b.angle_degrees,b.image_index))
                self.assertLess(a.reflection_gain,b.reflection_gain)
            self.assertEqual(hashes,{a.path:file_hash(package_path(take.path,a.path)) for a in saved.artifacts})
