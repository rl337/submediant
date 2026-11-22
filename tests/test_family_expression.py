"""Instrument-relative editorial intent preserves musical identity and controls."""
from dataclasses import replace
from pathlib import Path
import unittest
import numpy as np
from submediant.family_expression import ExpressionFamily,ExpressionEvaluator,FamilyExpressionOptions,FrameDirection,AttackPerformer
from submediant.phrase_directions import PerformanceMode,DirectionProfile,PerformanceOptions
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,PerformanceBinding
ROOT=Path(__file__).resolve().parents[1]

class FamilyExpressionTests(unittest.TestCase):
    def test_ramps_half_open_zero_strength_and_mode_baseline(self):
        e=ExpressionEvaluator(FamilyExpressionOptions());p=FrameDirection('p',DirectionProfile.AWKWARD,100,1100,.8,100)
        self.assertEqual(e.factor(ExpressionFamily.CHIP,100,0,(p,),PerformanceMode.NORMAL),1)
        self.assertEqual(e.factor(ExpressionFamily.CHIP,1100,0,(p,),PerformanceMode.NORMAL),1)
        self.assertLess(e.factor(ExpressionFamily.CHIP,250,0,(p,),PerformanceMode.NORMAL),e.factor(ExpressionFamily.CHIP,900,0,(p,),PerformanceMode.NORMAL))
        for mode in PerformanceMode:
            self.assertEqual(e.factor(ExpressionFamily.CHIP,400,1,(replace(p,intensity=0),),mode),e.factor(ExpressionFamily.CHIP,400,1,(),mode))
        self.assertEqual(e.factor(ExpressionFamily.CHIP,400,1,(p,),PerformanceMode.NON_EXPRESSIVE),1)
    def test_native_guitar_audio_changes_but_authored_controls_and_source_do_not(self):
        from submediant.phrase_directions import PhraseDirection
        song=MusicalSong.load(ROOT/'tests/fixtures/guitar-techniques.song.json');studio=EquipmentStudioDefinition.load(ROOT/'studios/cedar-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/cedar.binding.json')
        directed=replace(song,tempo_bpm=120,phrases=(PhraseDirection('p',DirectionProfile.AWKWARD,0,song.duration_frames/12000,tuple(p.id for p in song.parts),1,0),))
        neutral=EquipmentStudio(studio).session(song,binding).render();session=EquipmentStudio(studio).session(directed,binding);actual=session.render();self.assertNotEqual(neutral.wav,actual.wav)
        plan=next(d for d in session.plan.devices if d.notes)
        for a,b in zip(sorted(song.parts[0].notes,key=lambda n:(n.start_frame,n.id)),plan.notes):
            self.assertEqual((a.pitch,a.bends,a.start_frame,a.duration_frames,a.slide_from,a.finger_lift),(b.pitch,b.bends,b.start_frame,b.duration_frames,b.slide_from,b.finger_lift))
            self.assertLessEqual(b.velocity,a.velocity)
        self.assertEqual(EquipmentStudio(studio).session(directed,binding,performance_mode=PerformanceMode.NON_EXPRESSIVE).render().wav,neutral.wav)
    def test_percussion_controls_articulation_and_order_survive(self):
        from submediant.percussion_events import DrumStrike,CymbalStrike,HatPosition,HatState,Choke,DrumArticulation,StrikeZone
        from submediant.performance_model import MusicalPart
        from submediant.component_model import InstrumentFamily
        events=(HatPosition('open',0,'hat',HatState.OPEN),CymbalStrike('hat',100,'hat',.7,zone=StrikeZone.EDGE),DrumStrike('ghost',500,'snare',.3,articulation=DrumArticulation.GHOST),Choke('stop',900,'hat'))
        p=MusicalPart('drums',InstrumentFamily.PERCUSSION,(),events)
        performer=AttackPerformer(ExpressionEvaluator(FamilyExpressionOptions()));spans=(FrameDirection('p',DirectionProfile.AWKWARD,0,1000,1,0),)
        a=performer.resolve_events(p.events,ExpressionFamily.PERCUSSION,spans,PerformanceMode.NORMAL)
        b=performer.resolve_events(tuple(reversed(p.events)),ExpressionFamily.PERCUSSION,spans,PerformanceMode.NORMAL)
        self.assertEqual({e.id:e for e in a},{e.id:e for e in b});self.assertEqual(a[0],events[0]);self.assertEqual(a[-1],events[-1]);self.assertEqual(a[1].zone,StrikeZone.EDGE);self.assertEqual(a[2].articulation,DrumArticulation.GHOST)
        self.assertLess(a[1].velocity,.7)
        with self.assertRaisesRegex(ValueError,'already'):performer.resolve_events(a,ExpressionFamily.PERCUSSION,spans,PerformanceMode.NORMAL)
    def test_actual_bass_and_rock_drums_render_with_native_expression(self):
        cases=(('examples/performance/string-families/bass-phrase.song.json','examples/performance/string-families/solid-wood-bass.equipment.json','examples/performance/string-families/family.binding.json'),('examples/performance/chicago-jazz.song.json','studios/chicago-jazz.equipment.json','examples/performance/chicago-jazz.binding.json'))
        for sp,dp,bp in cases:
            with self.subTest(song=sp):
                song=MusicalSong.load(ROOT/sp);studio=EquipmentStudioDefinition.load(ROOT/dp);binding=PerformanceBinding.load(ROOT/bp)
                stop=24000
                parts=tuple(replace(p,notes=tuple(replace(n,duration_frames=min(n.duration_frames,stop-n.start_frame)) for n in p.notes if n.start_frame<stop),events=tuple(e for e in p.events if e.frame<stop)) for p in song.parts)
                song=replace(song,duration_frames=stop,parts=parts,phrases=())
                a=EquipmentStudio(studio).session(song,binding).render();session=EquipmentStudio(studio).session(song,binding,performance_mode=PerformanceMode.AWKWARD)
                for device in session.plan.devices:
                    if hasattr(device.definition,'validate_events'):device.definition.validate_events(device.notes)
                b=session.render()
                from submediant.audio_component import BlockOptions
                import tempfile
                class TinyBlocks(EquipmentStudioConfig):
                    def get_block_options(self):return BlockOptions(17)
                with tempfile.TemporaryDirectory() as directory:
                    with EquipmentStudio(studio,TinyBlocks).session(song,binding,performance_mode=PerformanceMode.AWKWARD).export(Path(directory)/'song.wav') as spooled:
                        self.assertEqual(b.wav,spooled.wav)
                self.assertNotEqual(a.wav,b.wav)
                self.assertEqual(a.wav,EquipmentStudio(studio).session(song,binding,performance_mode=PerformanceMode.NON_EXPRESSIVE).render().wav)

    def test_both_duration_driven_kits_use_native_velocity(self):
        from submediant.performance_model import Note,MusicalPart,PartAssignment
        from submediant.component_model import InstrumentFamily
        for kind in ('drum-kit','pocket-drum-kit'):
            with self.subTest(kind=kind):
                definition=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,id='kit-test',devices=[dict(id='kit',label='Kit',kind=kind),dict(id='mix',label='Master',kind='mixer')],connections=[dict(source=['kit','out'],target=['mix','in'],gain=1)],master=['mix','out']))
                notes=(Note('kick',0,1000,36,.6,'k'),Note('hat',1200,800,42,.5,'h'))
                song=MusicalSong('Kit test',2400,(MusicalPart('drums',InstrumentFamily.PERCUSSION,notes),));binding=PerformanceBinding((PartAssignment('drums','kit'),))
                a=EquipmentStudio(definition).session(song,binding).render();b=EquipmentStudio(definition).session(song,binding,performance_mode=PerformanceMode.GOAT).render();self.assertNotEqual(a.wav,b.wav)

    def test_neutral_options_and_bowed_alias_conflict_and_real_injection(self):
        from submediant.bowed_performance import BowedInterpretationOptions
        class Conflict(EquipmentStudioConfig):
            def get_performance_options(self):return PerformanceOptions(PerformanceMode.GOAT)
            def get_bowed_interpretation_options(self):return BowedInterpretationOptions(performance_mode=PerformanceMode.AWKWARD)
        song=MusicalSong.load(ROOT/'tests/fixtures/guitar-techniques.song.json');studio=EquipmentStudioDefinition.load(ROOT/'studios/cedar-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/cedar.binding.json')
        with self.assertRaisesRegex(ValueError,'Conflicting'):EquipmentStudio(studio,Conflict).session(song,binding)
        class Quiet(ExpressionEvaluator):
            implementation_id='test.quiet-v1'
            def factor(self,*args,**kw):return .2
        class Injected(EquipmentStudioConfig):
            def get_expression_evaluator_class(self):return Quiet
        baseline=EquipmentStudio(studio).session(song,binding).render()
        actual=EquipmentStudio(studio,Injected).session(song,binding,performance_mode=PerformanceMode.GOAT).render();self.assertNotEqual(actual.wav,baseline.wav)
        self.assertIn('test.quiet-v1',actual.plan.interpretation_identity)

if __name__=='__main__':unittest.main()
