"""A resolved mallet performance executes on the ordinary integer recipe VM."""
from dataclasses import replace
import unittest

from submediant.mallet_performance import MalletScore,ScoredMalletStrike,MalletRole,MalletPerformer
from submediant.mallet_recipe_compiler import (compile_mallet_arrangement,MalletArrangementConfig,
    MalletCompilationLimits)
from submediant.phrase_directions import DirectionProfile,PhraseDirection,PerformanceMode
from submediant.studio import Studio,StudioDefinition


def score():
    notes = tuple(ScoredMalletStrike(f'n{i}','xylo',beat,.5,pitch,.66,MalletRole.MELODY)
                  for i,(beat,pitch) in enumerate(((0,76),(.5,79),(1,84),(1.5,88))))
    return MalletScore('Short modal phrase',120,2,notes,
        (PhraseDirection('p',DirectionProfile.GOAT,0,2,('xylo',),1,0),))


class MalletRecipeCompilerTests(unittest.TestCase):
    def test_real_studio_replay_repeatability_and_source_preservation(self):
        source = score()
        first = compile_mallet_arrangement(source)
        second = compile_mallet_arrangement(source)
        self.assertEqual(first.wav,second.wav)
        self.assertEqual(first.compiler_identity,second.compiler_identity)
        self.assertEqual(first.performance.score,source)
        self.assertEqual(first.wav,Studio(StudioDefinition.modal()).session(first.song).render_audio())
        self.assertLess(first.peak_pcm,32767); self.assertLess(first.asset_peak_pcm,32767)
        self.assertGreater(first.peak_pcm,100)
        for placed,resolved in zip(first.song.events,first.performance.strikes):
            self.assertEqual(placed.offset_frames,resolved.frame)
            self.assertIsNone(placed.trim_end_frames)

    def test_brightness_changes_numerators_but_preserves_poles_and_late_scope(self):
        source = score()
        neutral = compile_mallet_arrangement(source,PerformanceMode.NON_EXPRESSIVE)
        shaped = compile_mallet_arrangement(source)
        self.assertNotEqual(neutral.wav,shaped.wav)
        for a,b in zip(neutral.song.events,shaped.song.events):
            pa = neutral.song.bundles[a.source.bundle].assets[a.source.asset].recipe
            pb = shaped.song.bundles[b.source.bundle].assets[b.source.asset].recipe
            ma = next(n for n in pa.nodes if n.op=='modal').modes
            mb = next(n for n in pb.nodes if n.op=='modal').modes
            self.assertEqual([(m.a1_q30,m.a2_q30) for m in ma],[(m.a1_q30,m.a2_q30) for m in mb])
        # A direction starting after a strike must not recolor its existing tail.
        later = replace(source,phrases=(replace(source.phrases[0],start_beat=1),))
        plain = compile_mallet_arrangement(replace(source,phrases=()))
        with_later = compile_mallet_arrangement(later)
        self.assertEqual(plain.wav[44:44+12000*2],with_later.wav[44:44+12000*2])

    def test_config_injects_the_real_performer_and_keeps_controls_in_identity(self):
        class Quiet(MalletPerformer):
            implementation_id = 'test.quiet-mallet-v1'
            def target(self,*args): return .2, -4.
        class QuietConfig(MalletArrangementConfig):
            def get_performer_class(self): return Quiet
        normal = compile_mallet_arrangement(score())
        quiet = compile_mallet_arrangement(score(),config_type=QuietConfig)
        self.assertNotEqual(normal.wav,quiet.wav)
        self.assertNotEqual(normal.compiler_identity,quiet.compiler_identity)
        self.assertLess(quiet.peak_pcm,normal.peak_pcm)

    def test_aggregate_preflight_rejects_before_rendering_any_asset(self):
        from unittest.mock import patch
        class TinyBudget(MalletArrangementConfig):
            def get_compilation_limits(self): return MalletCompilationLimits(max_asset_frames=100)
        with patch('submediant.mallet_recipe_compiler.render_recipe',side_effect=AssertionError('DSP ran')):
            with self.assertRaisesRegex(ValueError,'Aggregate'):
                compile_mallet_arrangement(score(),config_type=TinyBudget)

    def test_asset_96_to_97_boundary_and_ordinary_replay(self):
        class ShortVoices(MalletArrangementConfig):
            def get_voice_options(self): return replace(super().get_voice_options(),tail_ms=100)
        notes = tuple(ScoredMalletStrike(f'n{i}','xylo',i*.25,.1,76,.2+i*.001,MalletRole.MELODY)
                      for i in range(97))
        source = MalletScore('Asset boundary',120,25,notes)
        result = compile_mallet_arrangement(source,config_type=ShortVoices)
        self.assertEqual([len(b.assets) for b in result.song.bundles.values()],[96,1])
        self.assertEqual(result.wav,Studio(StudioDefinition.modal()).session(result.song).render_audio())

    def test_ids_do_not_drive_expression_and_excess_rings_fail_headroom(self):
        source = score()
        renamed = replace(source,strikes=tuple(replace(s,id='renamed-'+s.id) for s in source.strikes))
        a = compile_mallet_arrangement(source); b = compile_mallet_arrangement(renamed)
        self.assertEqual(a.wav,b.wav); self.assertNotEqual(a.compiler_identity,b.compiler_identity)
        notes = tuple(ScoredMalletStrike(f'ring{i}-{voice}','xylo',i/12000,.1,
                      65+voice,.66,MalletRole.MELODY) for i in range(24) for voice in range(2))
        excessive = MalletScore('Excess overlapping rings',120,1,notes)
        with self.assertRaisesRegex(ValueError,'Arrangement exceeds headroom'):
            compile_mallet_arrangement(excessive)


if __name__ == '__main__': unittest.main()
