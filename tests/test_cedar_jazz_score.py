"""The authored solo remains thirty seconds, playable, swung and physical Cedar."""
from pathlib import Path
import json,unittest
from submediant import MusicalSong,PerformanceBinding,EquipmentStudioDefinition
from submediant.equipment_model import SixStringCedarElectricDefinition

ROOT=Path(__file__).resolve().parents[1]/'examples/performance/cedar-jazz'


class CedarJazzScoreTests(unittest.TestCase):
    def test_score_harmony_timing_and_physical_family(self):
        song=MusicalSong.load(ROOT/'song.json');harmony=json.loads((ROOT/'harmony.json').read_text());studio=EquipmentStudioDefinition.load(ROOT/'studio.json')
        instrument=next(d for d in studio.devices if d.id=='guitar')
        self.assertIsInstance(instrument,SixStringCedarElectricDefinition);self.assertEqual(song.duration_frames,720000);self.assertEqual(song.tempo_bpm,128)
        self.assertEqual(len(song.parts),1);notes=song.parts[0].notes;self.assertEqual(len(notes),144)
        instrument.validate_events(notes);self.assertEqual({n.voice for n in notes},{f'string-{i}' for i in range(1,7)})
        for n in notes:
            self.assertLessEqual(n.pitch-instrument.tuning[int(n.voice[-1])-1],12)
            self.assertLessEqual(n.end_frame,song.duration_frames)
        self.assertEqual(len(harmony['bars']),16);self.assertEqual(harmony['bars'][-1]['stopFrame'],song.duration_frames)
        self.assertEqual([b['chord'] for b in harmony['bars'][:4]],['Dm9','G13','Cmaj9','A7(b9)']);self.assertEqual(harmony['bars'][-1]['chord'],'C6/9')
        for bar in harmony['bars']:
            with self.subTest(bar=bar['number']):
                start=(bar['number']-1)*45000;self.assertEqual((bar['startFrame'],bar['stopFrame']),(start,start+45000))
                arpeggio=sorted((n for n in notes if n.id.startswith(f"bar-{bar['number']:02d}-arp-")),key=lambda n:n.start_frame)
                self.assertEqual([n.start_frame-start for n in arpeggio],[0,7500,11250,18750,22500,30000,33750,41250])
        self.assertGreater(len({n.velocity for n in notes}),3)
        binding=PerformanceBinding.load(ROOT/'binding.json');self.assertEqual(binding.assignments[0].device,'guitar')
