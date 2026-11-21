"""The fitted preset remains ordinary reusable equipment, separate from music."""
from pathlib import Path
from dataclasses import replace
import unittest
import tempfile
import numpy as np
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.percussion_models import AcousticControls,DrumArticulation,RockDrumKitDefinition
ROOT=Path(__file__).resolve().parents[1]


class JazzPercussionTests(unittest.TestCase):
    def test_fitted_studio_and_baseline_reuse_identical_score(self):
        path=ROOT/'examples/performance/chicago-jazz.song.json';before=path.read_bytes()
        song=MusicalSong.load(path);binding=PerformanceBinding.load(ROOT/'examples/performance/chicago-jazz.binding.json')
        studio=EquipmentStudioDefinition.load(ROOT/'studios/chicago-jazz.equipment.json')
        kit=next(d for d in studio.devices if isinstance(d,RockDrumKitDefinition))
        self.assertEqual(len(kit.pieces),2)
        self.assertTrue(any(e.articulation is DrumArticulation.GHOST for e in song.parts[0].events))
        # Short prefix exercises normal spooled playback and real console routes.
        song=replace(song,duration_frames=24000,parts=(replace(song.parts[0],events=tuple(e for e in song.parts[0].events if e.frame<24000)),))
        outputs=[]
        baseline=replace(kit,piece_definitions=tuple(replace(p,controls=AcousticControls()) for p in kit.pieces))
        for candidate in (studio,replace(studio,devices=tuple(baseline if d.id==kit.id else d for d in studio.devices))):
            with tempfile.TemporaryDirectory() as folder, EquipmentStudio(candidate).session(song,binding).export(Path(folder)/'audio.wav') as result:
                outputs.append(np.frombuffer(result.pcm.tobytes(),dtype='<i2').copy())
                self.assertTrue(np.isfinite(outputs[-1]).all());self.assertTrue(np.any(outputs[-1]))
        self.assertFalse(np.array_equal(*outputs));self.assertEqual(path.read_bytes(),before)
