"""Musical acceptance checks for the authored minute, without repeatedly rendering it."""
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch

from submediant.component_model import RATE
from submediant.performance_model import MusicalSong,PerformanceBinding,MusicalPart,PartAssignment
from submediant.equipment_model import EquipmentStudioDefinition,GuitarDefinition,MixerDefinition,Endpoint,Connection
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_execution import MAX_OBSERVED_SAMPLES

ROOT=Path(__file__).resolve().parents[1]


class PorchlightScoreTests(unittest.TestCase):
    def test_arpeggio_progression_blues_coda_and_tonic_bend(self):
        song=MusicalSong.load(ROOT/'examples/performance/slide-study.song.json');notes=song.parts[0].notes
        self.assertEqual(song.duration_frames,RATE*60)
        chords=({0,4,7},{7,11,2},{9,0,4},{5,9,0})
        for bar in range(16):
            with self.subTest(bar=bar):
                pitches={n.pitch%12 for n in notes if bar*72000<=n.start_frame<(bar+1)*72000}
                self.assertEqual(pitches,chords[bar%4])
        ending=[n for n in notes if n.start_frame>=RATE*48]
        self.assertTrue(ending)
        self.assertEqual({n.pitch%12 for n in ending},{0,3,5,6,7,10})
        final=max((n for n in ending if n.bends),key=lambda n:n.start_frame)
        self.assertEqual(final.end_frame,song.duration_frames)
        self.assertEqual((final.pitch+final.bends[-1].semitones)%12,0)
        self.assertTrue(any(n.slide_from for n in notes))
        self.assertEqual({n.voice for n in notes},{f'string-{i}' for i in range(1,7)})
        self.assertGreater(len({n.velocity for n in notes}),5)
        tuning=(40,45,50,55,59,64)
        self.assertTrue(all(0<=n.pitch-tuning[int(n.voice[-1])-1]<=12 for n in notes))

    def test_minute_plans_fit_internal_capture_limit_in_both_studios(self):
        song=MusicalSong.load(ROOT/'examples/performance/slide-study.song.json')
        for name in ('cedar','neon'):
            with self.subTest(studio=name):
                studio=EquipmentStudioDefinition.load(ROOT/f'studios/{name}-room.equipment.json')
                binding=PerformanceBinding.load(ROOT/f'examples/performance/{name}.binding.json')
                session=EquipmentStudio(studio).session(song,binding)
                self.assertLessEqual(session.plan.output_frames*len(session.plan.signals),MAX_OBSERVED_SAMPLES)
                self.assertGreater(session.plan.output_frames,RATE*60)
                self.assertLess(session.plan.output_frames,RATE*62)

    def test_batch_oracle_limit_still_fails_before_execution(self):
        song=MusicalSong.load(ROOT/'examples/performance/slide-study.song.json')
        studio=EquipmentStudioDefinition.load(ROOT/'studios/cedar-room.equipment.json')
        binding=PerformanceBinding.load(ROOT/'examples/performance/cedar.binding.json')
        session=EquipmentStudio(studio).session(song,binding)
        with patch('submediant.performance_execution.MAX_OBSERVED_SAMPLES',1),patch.object(session.renderer.factories.guitar,'create') as factory:
            with self.assertRaisesRegex(ValueError,'Batch observation sample limit'):
                session.render()
            factory.assert_not_called()
