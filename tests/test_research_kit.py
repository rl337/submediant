"""Default acoustic hierarchy, joint hat semantics and prepared-hit lifetimes."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import numpy as np
from submediant.percussion_models import *
from submediant.percussion_acoustics import AcousticExcitation
from submediant.percussion_preparation import AcousticPreparation,PreparationOptions
from submediant.percussion_config import PercussionConfig
from submediant.equipment_model import decode_device
from submediant.audio_component import BlockOptions
from percussion_render_support import kit_factory


def source(piece,options=None): return AcousticExcitation(piece,338,AcousticPreparation(options or PreparationOptions()))

def total(result): return sum(result.outputs.values())


class ResearchKitTests(unittest.TestCase):
    def test_default_version_and_explicit_legacy_and_inventory_roundtrip(self):
        base=dict(kind='rock-drum-kit',id='kit',label='Kit')
        current=decode_device(base);old=decode_device(dict(base,modelVersion='1'))
        self.assertEqual(current.model_version,'2');self.assertEqual(old.model_version,'1')
        self.assertTrue(all(isinstance(p,AcousticPiece) for p in current.pieces))
        self.assertEqual(next(p for p in current.pieces if isinstance(p,HiHatDefinition)).assembly.plates,2)
        for version in ('0','3'):
            with self.subTest(version=version),self.assertRaises(ValueError): decode_device(dict(base,modelVersion=version))
        restored=decode_device(dict(base,pieces=[encode_piece(p) for p in current.pieces]))
        self.assertEqual(restored.pieces,current.pieces)
        bad=encode_piece(current.pieces[0]);bad['profile']='wrong-family'
        with self.assertRaises(ValueError): decode_device(dict(base,pieces=[bad]))

    def test_open_and_closed_use_their_actual_calibrated_pair_profiles(self):
        p=RockHiHatDefinition('hat','Hat',controls=AcousticControls());strike=CymbalStrike('hit',0,'hat',.56)
        seed=int.from_bytes(sha256(b'338:hat:hit').digest()[:8],'little')
        for state,profile in ((HatState.OPEN,p.profile.opened),(HatState.CLOSED,p.profile.closed)):
            with self.subTest(state=state):
                events=(HatPosition('position',0,'hat',state),strike)
                actual=total(source(p).process(events,{},profile.frames))
                expected=AcousticPreparation(PreparationOptions()).render(profile,seed,.56).total()*p.level.as_dsp_float()
                np.testing.assert_allclose(actual,expected,atol=1e-15,rtol=0)
        component=piece_component(p,('kit','hat'))
        self.assertEqual({c.id for c in component.children},{'excitation','contact','resonance','wash','sum'})

    def test_choke_prefix_causality_and_same_frame_new_strike(self):
        p=RockHiHatDefinition('hat','Hat');events=(HatPosition('open',0,'hat',HatState.OPEN),CymbalStrike('a',0,'hat',.6))
        a=total(source(p).process(events,{},12000))
        stopped=(*events,HatPosition('close',4000,'hat',HatState.CLOSED))
        b=total(source(p).process(stopped,{},12000))
        np.testing.assert_array_equal(a[:4000],b[:4000]);self.assertFalse(np.any(b[4120:]))
        c=total(source(p).process((*stopped,CymbalStrike('b',4000,'hat',.6)),{},12000))
        self.assertTrue(np.any(c[4200:6000]))
        self.assertEqual(selected_profile(p,CymbalStrike('b',4000,'hat',.6),stopped),p.profile.closed)

    def test_preparation_is_block_size_independent_and_cleans_cancellation(self):
        p=RockHiHatDefinition('hat','Hat');events=(CymbalStrike('hit',0,'hat',.6),)
        expected=None
        for size in (127,2048,4093):
            with self.subTest(size=size),tempfile.TemporaryDirectory() as folder:
                voice=source(p,PreparationOptions(directory=Path(folder)))
                blocks=list(voice.audio_blocks(events,{},1025,BlockOptions(size)))
                actual=np.concatenate([total(block) for block in blocks])
                if expected is None: expected=actual
                else: np.testing.assert_array_equal(actual,expected)
                self.assertEqual(list(Path(folder).iterdir()),[])
                stream=voice.audio_blocks(events,{},1025,BlockOptions(size));next(stream)
                self.assertTrue(list(Path(folder).iterdir()));stream.close()
                self.assertEqual(list(Path(folder).iterdir()),[])

    def test_duplicate_instances_and_reordering_preserve_per_piece_outputs(self):
        pieces=(RockHiHatDefinition('left','Left'),RockHiHatDefinition('right','Right'),CrashDefinition('crash','Crash'))
        events=(HatPosition('open',0,'left',HatState.OPEN),CymbalStrike('a',0,'left',.5),CymbalStrike('b',0,'right',.5),CymbalStrike('c',0,'crash',.5),Choke('stop',200,'left'))
        d=RockDrumKitDefinition('kit','Kit',piece_definitions=pieces)
        first=kit_factory().create(d).process(events,{},1025)
        second=kit_factory().create(replace(d,piece_definitions=tuple(reversed(pieces)))).process(events,{},1025)
        for piece in pieces: np.testing.assert_array_equal(first.outputs[piece.id],second.outputs[piece.id])
        unchanged=kit_factory().create(d).process(events[:-1],{},1025)
        for name in ('right','crash'): np.testing.assert_array_equal(first.outputs[name],unchanged.outputs[name])

    def test_articulation_and_profile_compatibility_fail_early(self):
        d=RockDrumKitDefinition('kit','Kit')
        with self.assertRaisesRegex(ValueError,'Ghost'): d.validate_events((DrumStrike('ghost',0,'kick',.5,articulation=DrumArticulation.GHOST),))
        with self.assertRaisesRegex(ValueError,'zones'): d.validate_events((CymbalStrike('accent',0,'ride',.5,articulation=DrumArticulation.ACCENT),))
        with self.assertRaises(ValueError): replace(ROCK_PROFILES.hat,closed=ROCK_PROFILES.crash)
        with self.assertRaises(ValueError): RockHiHatDefinition('h','Hat',controls=AcousticControls(pitch=1))
        with self.assertRaises(ValueError): HighTomDefinition('t','Tom',controls=AcousticControls(brightness=1))

    def test_failed_preparation_cleans_private_files(self):
        with tempfile.TemporaryDirectory() as folder:
            voice=source(CrashDefinition('c','Crash'),PreparationOptions(directory=Path(folder)))
            with patch.object(voice.compiler,'render',side_effect=OSError('disk full')):
                with self.assertRaisesRegex(OSError,'disk full'):
                    next(voice.audio_blocks((CymbalStrike('hit',0,'c',.5),),{},1025,BlockOptions()))
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_membrane_workspace_guard_includes_calibration_temporaries(self):
        for profile,limit in ((replace(ROCK_PROFILES.high_tom,frames=120000),32*1024*1024),(ROCK_PROFILES.high_tom,4*1024*1024)):
            with self.subTest(frames=profile.frames,limit=limit):
                compiler=AcousticPreparation(PreparationOptions(scratch_bytes=limit))
                with self.assertRaisesRegex(ValueError,'workspace'):
                    compiler.render(profile,0,.5)

    def test_topology_and_legacy_articulation_reject_incompatible_data(self):
        from submediant.percussion_legacy import RockDrumKitDefinition as LegacyRock
        with self.assertRaises(ValueError): HighTomDefinition('t','Tom',profile=ROCK_PROFILES.snare)
        with self.assertRaises(ValueError): RideDefinition('r','Ride',profile=ROCK_PROFILES.hat)
        with self.assertRaises(ValueError): LegacyRock('kit','Kit').validate_events((DrumStrike('g',0,'snare',.4,articulation=DrumArticulation.GHOST),))

    def test_injected_preparation_receives_effective_controls_and_identity(self):
        from pyiv import get_injector
        from submediant.percussion_factory import PercussionKitFactory
        class ProbePreparation(AcousticPreparation):
            implementation_id='test-preparation-v1'
            calls=[]
            def render(self,profile,seed,velocity,**kwargs):
                self.calls.append((profile.id,kwargs))
                return super().render(profile,seed,velocity,**kwargs)
        class StudioConfig(PercussionConfig):
            def get_acoustic_preparation_class(self): return ProbePreparation
        factory=get_injector(StudioConfig()).inject(PercussionKitFactory)
        piece=RockHiHatDefinition('hat','Hat',controls=AcousticControls(brightness=3.2))
        definition=RockDrumKitDefinition('kit','Kit',piece_definitions=(piece,))
        actual=factory.create(definition).process((CymbalStrike('hit',0,'hat',.5),),{},128)
        self.assertTrue(np.any(actual.outputs['hat']))
        self.assertEqual(ProbePreparation.calls[0][1]['brightness'],3.2)
        self.assertIn('test-preparation-v1',factory.implementation_identity())

    def test_overlapping_long_hits_spool_instead_of_retaining_preparations(self):
        import tracemalloc
        with tempfile.TemporaryDirectory() as folder:
            voice=source(CrashDefinition('c','Crash'),PreparationOptions(directory=Path(folder)))
            events=tuple(CymbalStrike(f'hit-{i}',i*3,'c',.5) for i in range(6))
            stream=voice.audio_blocks(events,{},4096,BlockOptions(127))
            tracemalloc.start()
            try:
                block=next(stream)
                self.assertEqual(len(block.outputs['resonance']),127)
                self.assertEqual(len(list(Path(folder).glob('*/*/resonance.f64'))),6)
                self.assertLess(tracemalloc.get_traced_memory()[1],32*1024*1024)
            finally:
                tracemalloc.stop();stream.close()
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_preparation_cleanup_includes_invalid_input_setup(self):
        from submediant.audio_component import InputHistory
        class InvalidInput(AcousticExcitation):
            def input_history(self): return (InputHistory('missing',1),)
        with tempfile.TemporaryDirectory() as folder:
            voice=InvalidInput(CrashDefinition('c','Crash'),338,AcousticPreparation(PreparationOptions(directory=Path(folder))))
            with self.assertRaisesRegex(ValueError,'missing input'):
                next(voice.audio_blocks((),{},128,BlockOptions()))
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_rock_hat_accepts_jazz_tuning_as_default_without_changing_snare(self):
        from submediant.equipment_model import EquipmentStudioDefinition
        studio=EquipmentStudioDefinition.load(Path(__file__).resolve().parents[1]/'studios/chicago-jazz.equipment.json')
        jazz=next(d for d in studio.devices if isinstance(d,RockDrumKitDefinition))
        rock=RockDrumKitDefinition('kit','Kit')
        hat=next(p for p in rock.pieces if isinstance(p,RockHiHatDefinition))
        self.assertEqual(hat.controls,next(p for p in jazz.pieces if isinstance(p,RockHiHatDefinition)).controls)
        self.assertEqual(next(p for p in rock.pieces if isinstance(p,RockSnareDefinition)).controls,AcousticControls())
        self.assertEqual(decode_piece(dict(id='h',label='Hat',role='hi-hat')).controls,hat.controls)
        partial=decode_piece(dict(id='h',label='Hat',role='hi-hat',controls=dict(brightness=0)))
        self.assertEqual(partial.controls,replace(hat.controls,brightness=0))
        self.assertEqual(RockHiHatDefinition('h','Hat',controls=AcousticControls()).controls,AcousticControls())
