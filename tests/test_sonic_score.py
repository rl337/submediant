"""Natural overlapping rings, full rests and pre-DSP rejection for model scores."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.component_model import InstrumentFamily
from submediant.performance_model import Note,MusicalPart,MusicalSong,BendPoint
from submediant.sonic_model import SonicModel,SonicNote,SonicModelRenderer
from submediant.struck_bar_response import EffectiveMode,StruckBarResponse
from submediant.sonic_score import SonicScoreConfig,SonicScoreRenderer,SonicScoreOptions


def fixtures():
    model=SonicModel('probe',tuple(SonicNote(p,StruckBarResponse((EffectiveMode(f,.1,.08),),.0001,'Synthetic probe')) for p,f in ((48,130.),(60,260.))),'0'*64,'Synthetic')
    notes=(Note('a',0,24,48,.6,'left'),Note('b',600,24,48,.5,'left'),Note('c',600,24,60,.4,'right'))
    song=MusicalSong('Probe',24000,(MusicalPart('bar',InstrumentFamily.PERCUSSION,notes),))
    return model,song


class SonicScoreTests(unittest.TestCase):
    def test_backend_override_changes_samples_and_identity(self):
        from submediant.struck_bar_response import StruckBarRenderer
        class Quieter(StruckBarRenderer):
            implementation_id='test.quieter-struck-bar'
            def render(self,response):
                result=super().render(response)
                return replace(result,samples=result.samples*.5)
        class Custom(SonicScoreConfig):
            def get_struck_bar_renderer_class(self):return Quieter
        model,song=fixtures()
        baseline=get_injector(SonicScoreConfig()).inject(SonicScoreRenderer).render(model,song)
        actual=get_injector(Custom()).inject(SonicScoreRenderer).render(model,song)
        self.assertNotEqual(actual.render_identity,baseline.render_identity)
        np.testing.assert_array_equal(actual.samples,baseline.samples*.5)

    def test_repeated_and_two_voice_rings_match_independent_addition_and_leave_silence(self):
        calls=[]
        class Recording(SonicModelRenderer):
            def render(self,*args,**kwargs):calls.append(args[1]);return super().render(*args,**kwargs)
        class Custom(SonicScoreConfig):
            def get_sonic_model_renderer_class(self):return Recording
        renderer=get_injector(Custom()).inject(SonicScoreRenderer);model,song=fixtures()
        result=renderer.render(model,song);self.assertEqual(calls,[48,60]);self.assertEqual(result.max_simultaneous_rings,3)
        expected=np.zeros(24000)
        for note in song.parts[0].notes:
            strike=renderer.renderer.render(model,note.pitch)*note.velocity
            expected[note.start_frame:note.start_frame+len(strike)]+=strike
        expected*=renderer.options.master_gain
        np.testing.assert_array_equal(result.samples,expected)
        self.assertTrue(np.any(result.samples[624:1500]));self.assertEqual(max(abs(result.samples[6000:])),0)
        np.testing.assert_array_equal(result.samples,renderer.render(SonicModel.parse(model.to_json()),song).samples)
        short=replace(song,duration_frames=624)
        self.assertGreater(len(renderer.render(model,short).samples),624)

    def test_unsupported_inputs_and_budgets_fail_before_dsp(self):
        calls=[]
        class Recording(SonicModelRenderer):
            def render(self,*args,**kwargs):calls.append(1);return super().render(*args,**kwargs)
        class Custom(SonicScoreConfig):
            def get_sonic_model_renderer_class(self):return Recording
        model,song=fixtures();renderer=get_injector(Custom()).inject(SonicScoreRenderer)
        for notes in ((replace(song.parts[0].notes[0],pitch=61),),
                      (replace(song.parts[0].notes[0],bends=(BendPoint(0,1.),)),),
                      (song.parts[0].notes[0],replace(song.parts[0].notes[1],start_frame=0,voice='third'))):
            bad=replace(song,parts=(MusicalPart('bar',InstrumentFamily.PERCUSSION,notes),))
            with self.assertRaises(ValueError):renderer.render(model,bad)
        class Tiny(Custom):
            def get_score_options(self):return SonicScoreOptions(max_mix_samples=1)
        with self.assertRaises(ValueError):get_injector(Tiny()).inject(SonicScoreRenderer).render(model,song)
        self.assertEqual(calls,[])


if __name__=='__main__':unittest.main()
