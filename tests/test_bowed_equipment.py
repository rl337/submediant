"""The normal studio boundary resolves performances once and honors injection."""
from dataclasses import replace
from pathlib import Path
import tempfile,unittest
import numpy as np
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.bowed_performance import *
from submediant.phrase_directions import *
ROOT=Path(__file__).resolve().parents[1]


def short_song():
    song=MusicalSong.load(ROOT/'examples/performance/grain-and-ember.song.json')
    return replace(song,duration_frames=4*RATE,parts=(replace(song.parts[0],notes=(song.parts[0].notes[0],)),),phrases=(replace(song.phrases[0],end_beat=8),))


class BowedEquipmentTests(unittest.TestCase):
    def test_injected_options_reach_actual_audio_and_identity(self):
        class DifferentPerformer(EquipmentStudioConfig):
            def get_bowed_interpretation_options(self):
                options=super().get_bowed_interpretation_options()
                return replace(options,directions=tuple(replace(v,color_delta=-6,pressure_delta=-.3) if v.profile is DirectionProfile.AWKWARD else v for v in options.directions))
        song=short_song();definition=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/grain-and-ember.binding.json')
        results=[];identities=[]
        for config in (EquipmentStudioConfig,DifferentPerformer):
            session=EquipmentStudio(definition,config).session(song,binding)
            self.assertIs(session.song,song);self.assertTrue(session.plan.interpretation_trace)
            identities.append(session.plan.interpretation_identity)
            with tempfile.TemporaryDirectory() as folder,session.export(Path(folder)/'test.wav') as result:
                results.append(result.pcm.tobytes());self.assertTrue(np.any(np.frombuffer(results[-1],'<i2')))
        self.assertNotEqual(*identities);self.assertNotEqual(*results)
    def test_audio_plan_and_video_compilation_resolve_same_performance(self):
        from submediant.performance_execution import compile_performance
        song=short_song();definition=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/grain-and-ember.binding.json')
        session=EquipmentStudio(definition).session(song,binding)
        visual=compile_performance(song,definition,binding,session.layout,video=True,parameters=session.renderer.parameters,interpreter=session.interpreter)
        self.assertEqual(session.plan.devices,visual.devices)
        self.assertEqual(session.plan.interpretation_trace,visual.interpretation_trace)
        with self.assertRaisesRegex(ValueError,'interpreter'):compile_performance(song,definition,binding,session.layout)
    def test_guitar_direction_now_resolves_native_expression(self):
        from submediant.phrase_directions import PhraseDirection,DirectionProfile
        song=MusicalSong.load(ROOT/'tests/fixtures/guitar-techniques.song.json')
        definition=EquipmentStudioDefinition.load(ROOT/'studios/cedar-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/cedar.binding.json')
        phase=PhraseDirection('editorial',DirectionProfile.GOAT,0,.1,(song.parts[0].id,),.8,0)
        annotated=replace(song,tempo_bpm=120,phrases=(phase,))
        a=EquipmentStudio(definition).session(song,binding).render()
        b=EquipmentStudio(definition).session(annotated,binding).render()
        self.assertNotEqual(a.wav,b.wav);self.assertEqual(b.plan.interpretation_trace[0].status,'resolved')
