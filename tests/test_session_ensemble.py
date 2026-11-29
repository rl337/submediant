"""Acceptance score structure and the larger tabletop's actual cable clearance."""
from pathlib import Path
import json,unittest
from dataclasses import replace
from submediant.equipment_studio import EquipmentStudio
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.percussion_events import DrumStrike,HatPosition,HatState,CymbalStrike,StrikeZone
from submediant.tabletop_layout import validate_cable
ROOT=Path(__file__).resolve().parents[1]
class SessionEnsembleTests(unittest.TestCase):
    def test_recording_uses_one_kit_microphone_and_four_stereo_strips(self):
        from submediant.recording_model import RecordingStudioDefinition
        from submediant.microphone_model import MicrophoneDefinition
        from submediant.stereo_console import StereoMixerDefinition
        from submediant.component_model import PortKind
        d=EquipmentStudioDefinition.load(ROOT/'studios/session-ensemble.equipment.json')
        self.assertIsInstance(d,RecordingStudioDefinition)
        microphones=[v for v in d.devices if isinstance(v,MicrophoneDefinition)]
        self.assertEqual({v.id for v in microphones},{'rhythm-mic','lead-mic','bass-mic','drums-mic'})
        self.assertTrue(all(len(v.arrivals)==4 for v in microphones))
        self.assertEqual([e.source.port for e in d.emitters if e.source.device=='drums'],['out'])
        console=next(v for v in d.devices if isinstance(v,StereoMixerDefinition))
        self.assertEqual({c.id for c in console.channels},{'rhythm','lead','bass','drums'})
        self.assertEqual({c.source.device for c in d.connections if c.target.device=='mix'},{v.id for v in microphones})
        session=EquipmentStudio(d).session(MusicalSong.load(ROOT/'examples/performance/session-ensemble.song.json'),PerformanceBinding.load(ROOT/'examples/performance/session-ensemble.binding.json'))
        self.assertEqual(session.plan.master_ports,('left','right'))
        self.assertEqual(sum(c.kind is PortKind.ACOUSTIC for c in session.plan.layout.connections),16)

    def test_extended_form_strums_and_articulated_kit(self):
        source=ROOT/'examples/performance/session-ensemble.song.json';data=json.loads(source.read_text());song=MusicalSong.load(source)
        self.assertEqual(song.duration_frames,80*24000)
        self.assertEqual({p.id for p in song.parts},{'rhythm','lead','bass','drums'})
        raw=next(p for p in data['parts'] if p['id']=='rhythm')
        self.assertEqual({s['direction'] for s in raw['strums']},{'up','down'})
        self.assertTrue(all(n.start_frame>=60000 for p in song.parts if p.id!='drums' for n in p.notes))
        events=next(p.events for p in song.parts if p.id=='drums')
        self.assertTrue(any(e.frame<60000 and isinstance(e,DrumStrike) for e in events))
        self.assertTrue(any(e.frame>=31*60000 and e.piece=='floor-tom' for e in events))
        self.assertEqual({e.zone for e in events if isinstance(e,CymbalStrike)},set(StrikeZone))
        self.assertEqual({e.state for e in events if isinstance(e,HatPosition)},set(HatState))
    def test_bass_feature_leaves_space_and_lead_returns(self):
        song=MusicalSong.load(ROOT/'examples/performance/session-ensemble.song.json')
        parts={p.id:p for p in song.parts};start,end=780000,1260000
        self.assertFalse(any(n.start_frame<end and n.end_frame>start for n in parts['lead'].notes))
        self.assertTrue(any(n.start_frame<start for n in parts['lead'].notes))
        self.assertTrue(any(end<=n.start_frame<end+60000 and n.slide_from is None for n in parts['lead'].notes))
        feature=[n for n in parts['bass'].notes if start<=n.start_frame<end]
        self.assertEqual(len(feature),72)
        self.assertTrue(all(any(start+b*60000<=n.start_frame<start+(b+1)*60000 for n in feature) for b in range(8)))
        self.assertGreaterEqual(len({n.pitch for n in feature}),12)
        rhythm=next(p for p in json.loads((ROOT/'examples/performance/session-ensemble.song.json').read_text())['parts'] if p['id']=='rhythm')['strums']
        sparse=[c for c in rhythm if start<=c['startFrame']<end]
        self.assertEqual(len(sparse),8);self.assertLessEqual(max(c['velocity'] for c in sparse),.3)

    def test_four_minute_bound_and_default_block_capacity(self):
        from submediant.component_model import RATE,MAX_FRAMES
        from submediant.performance_model import Note
        from submediant.signal_spool import SpoolOptions
        song=MusicalSong.load(ROOT/'examples/performance/session-ensemble.song.json')
        self.assertEqual(MAX_FRAMES,240*RATE)
        self.assertEqual(replace(song,duration_frames=240*RATE).duration_frames,240*RATE)
        with self.assertRaises(ValueError): replace(song,duration_frames=240*RATE+1)
        last=Note('last',240*RATE-1,1,60,.5,'string-6')
        with self.assertRaises(ValueError): replace(last,duration_frames=2)
        strike=DrumStrike('last-hit',240*RATE-1,'kick',.5)
        with self.assertRaises(ValueError): replace(strike,frame=240*RATE)
        from submediant.audio_component import BlockOptions
        self.assertLessEqual(BlockOptions().frames,SpoolOptions().cache_samples)

    def test_tall_mixer_and_multiple_music_cards_have_clear_cables(self):
        definition=EquipmentStudioDefinition.load(ROOT/'studios/session-ensemble-mono.equipment.json')
        # Restore every channel's EQ controls to reproduce the original tall
        # AABB escape failure, independent of this song's compact console view.
        definition=replace(definition,devices=tuple(replace(d,parameter_bindings=()) if d.id=='mix' else d for d in definition.devices))
        studio=EquipmentStudio(definition)
        session=studio.session(MusicalSong.load(ROOT/'examples/performance/session-ensemble.song.json'),PerformanceBinding.load(ROOT/'examples/performance/session-ensemble.binding.json'))
        layout=session.plan.layout
        self.assertLessEqual(len(layout.placements),256)
        self.assertGreater(next(p.box[3] for p in layout.poses if p.key=='mix'),1000)
        self.assertTrue(any(p.angle<0 for p in layout.poses));self.assertTrue(any(p.angle>0 for p in layout.poses))
        self.assertEqual(len(layout.parts),4)
        for c in layout.connections:
            if not c.scope: validate_cable(layout,c)
        self.assertGreater(len(session.plan.signals),90)
        self.assertEqual(session.plan.output_frames,2014100)
        mixer=next(d for d in definition.devices if d.id=='mix')
        self.assertEqual(len(mixer.channels),11)
        routes=[c for c in definition.connections if c.source.device=='drums' and c.target.device=='mix']
        self.assertEqual({c.source.port for c in routes},{'kick','snare','high-tom','low-tom','floor-tom','hi-hat','crash','ride'})
        self.assertNotIn('out',{c.source.port for c in routes})
