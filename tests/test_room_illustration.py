"""Static room views use physical scene/capture identity and never execute audio."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from submediant import EquipmentStudioDefinition
from submediant.component_model import identity
from submediant.room_capture import RoomScene,RoomCaptureConfig,Point3
from submediant.room_illustration import RoomIllustrationOptions

ROOT=Path(__file__).resolve().parents[1]


class RoomIllustrationTests(unittest.TestCase):
    def test_presets_vertical_directions_metadata_and_audio_identity(self):
        from PIL import Image
        from submediant.performance_execution import PerformanceRenderer
        template=EquipmentStudioDefinition.load(ROOT/'studios/session-ensemble.equipment.json')
        with tempfile.TemporaryDirectory() as temporary:
            for name in ('rickshaw-stop','abbey-road-studio-two'):
                with self.subTest(name=name):
                    scene=RoomScene.load(ROOT/'studios/rooms'/(name+'.room.json'))
                    # Explicitly cover a vertical capsule axis, with no arbitrary azimuth.
                    scene=replace(scene,microphones=(replace(scene.microphones[0],forward=Point3(0,0,1)),*scene.microphones[1:]))
                    config=RoomCaptureConfig();compiled=config.compile(template,scene);before=identity(compiled)
                    output=Path(temporary)/(name+'.png')
                    with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('audio executed')):
                        metadata=config.illustrate(scene,compiled,output)
                    with Image.open(output) as image:
                        self.assertEqual(image.size,(1400,1000));self.assertEqual(json.loads(image.info['submediant']),metadata)
                    self.assertEqual(metadata['sceneId'],identity(scene));self.assertEqual(metadata['captureId'],before)
                    self.assertEqual(len(metadata['sources']),len(scene.sources));self.assertEqual(len(metadata['microphones']),len(scene.microphones))
                    self.assertEqual(identity(compiled),before)
                    first=output.read_bytes();config.illustrate(scene,compiled,output);self.assertEqual(first,output.read_bytes())
                    changed=replace(scene,provenance=scene.provenance+' changed')
                    with self.assertRaisesRegex(ValueError,'differs'):
                        config.illustrate(changed,compiled,output)
                    self.assertEqual(first,output.read_bytes())
                    with self.assertRaisesRegex(ValueError,'different files'):
                        config.illustrate(scene,compiled,output,protected_inputs=(output,))
                    # View options change only illustration identity.
                    alternate=config.illustrate(scene,compiled,output,options=RoomIllustrationOptions(1600,1100))
                    self.assertNotEqual(metadata['illustrationId'],alternate['illustrationId'])
                    self.assertEqual(alternate['captureId'],before)
