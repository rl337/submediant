"""Portable typed chip scores and phase/tail contracts, independent of productions."""
from dataclasses import replace
import unittest
import numpy as np
from submediant.chip_music_studio import *
from submediant.performance_model import Note,BendPoint

def fixture():
    note=Note('note',0,2400,60,.4,'line',finger_lift=False)
    score=ChipScore('fixture','Original test phrase',120,4,(ChipPart('part','base',(note,)),),mode='C',drone_midi=60)
    studio=ChipStudioDefinition((ChipPatch('voice',ChipKind.PULSE,.05),),(('part','voice'),))
    return score,studio

class ChipStudioTests(unittest.TestCase):

    def test_score_clock_roundtrip_and_rejected_guitar_fields(self):
            for score in (fixture()[0],):
                with self.subTest(score=score.id):
                    self.assertEqual(ChipScore.from_dict(score.to_dict()),score)
                    self.assertEqual(score.frame(score.bars*4),score.frames)
                    self.assertLessEqual(abs(score.frames/RATE-score.bars*240/score.bpm),.5/RATE)
                    bad=score.to_dict();bad['parts'][0]['notes'][0]['slide_from']='prior'
                    with self.assertRaises(ValueError):ChipScore.from_dict(bad)
            n=Note('n',0,2400,69,.5,'line')
            with self.assertRaises(ValueError):ChipPart('p','bed',(n,))
            n=replace(n,finger_lift=False)
            with self.assertRaises(ValueError):ChipPart('p','bed',(n,replace(n,id='other')))

    def test_phase_expression_repetition_and_binding_preflight(self):
            r=ChipMusicRenderer();patch=ChipPatch('voice',ChipKind.PULSE,.1)
            n=Note('n',0,12000,69,.5,'line',finger_lift=False)
            dry=r.voice(n,patch)
            np.testing.assert_array_equal(dry,r.voice(n,patch))
            expressive=r.voice(replace(n,bends=(BendPoint(0,-1),BendPoint(2400,0))),replace(patch,vibrato_cents=10))
            self.assertFalse(np.array_equal(dry,expressive))
            self.assertEqual(len(dry),n.duration_frames+round(patch.release*RATE))
            self.assertLess(abs(dry[-1]),1e-15)
            score=ChipScore('test','Test',100,4,(ChipPart('part','bed',(n,)),))
            with self.assertRaises(ValueError):r.render(score,ChipStudioDefinition((patch,),()))
            with self.assertRaises(ValueError):ChipStudioDefinition((patch,),(('part','unknown'),))

    def test_bent_pitch_integrates_frequency_instead_of_multiplying_time(self):
            r=ChipMusicRenderer();patch=ChipPatch('test',ChipKind.PAD,.1,attack=.001,release=.01)
            note=Note('sweep',0,7200,69,.8,'line',bends=(BendPoint(0,-12),BendPoint(4800,0)),finger_lift=False)
            pcm=r.voice(note,patch)[:4800]
            crossings=np.count_nonzero((pcm[:-1]<0)&(pcm[1:]>=0))
            # Integral of 220*2**(t/.2) over 0..0.2 seconds; endpoint uncertainty <1 cycle.
            expected=220*.2/np.log(2)
            self.assertLess(abs(crossings-expected),1.5)

    def test_finite_stereo_tails_fold_without_losing_samples(self):
        target=np.zeros((8,2));signal=np.arange(24).reshape(12,2)
        fold_into(target,6,signal)
        expected=np.zeros_like(target)
        for i,row in enumerate(signal):expected[(6+i)%8]+=row
        np.testing.assert_array_equal(target,expected)
        score,studio=fixture()
        stems=ChipMusicRenderer().render(score,studio)
        self.assertEqual(set(stems),{'base'})
        self.assertEqual(stems['base'].shape,(score.frames,2))
        self.assertTrue(np.isfinite(stems['base']).all())
        self.assertGreater(np.max(abs(stems['base'])),0)

    def test_di_substitution_changes_the_used_renderer(self):
        from pyiv import get_injector
        class Quiet(ChipMusicRenderer):
            def voice(self,note,patch):return super().voice(note,patch)*.5
        class Config(ChipStudioConfig):
            def get_renderer_class(self):return Quiet
        score,studio=fixture()
        rendered=get_injector(Config()).inject(ChipMusicRenderer).render(score,studio)
        np.testing.assert_array_equal(rendered['base'],ChipMusicRenderer().render(score,studio)['base']*.5)
