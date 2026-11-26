"""Annotation and archive safeguards for the report-only performance benchmark."""
import io,tarfile,tempfile,unittest
from pathlib import Path
from scripts.urmp_phrase_study import parse_notes,event_rows,choose_excerpt,acquire

class URMPPhraseTests(unittest.TestCase):
    def test_annotation_units_and_invalid_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'n.txt';p.write_text('1.25 440 .5\n1.75 442 .25\n')
            ns=parse_notes(p);self.assertEqual(ns[0]['pitch'],69);self.assertEqual(ns[0]['cents'],0)
            es=event_rows(ns,'violin');self.assertEqual(es[0]['start_frame'],30000);self.assertEqual(es[0]['duration_frames'],12000)
            self.assertEqual(es[0]['string'],'string-3');self.assertEqual(es[0]['semitones_above_open'],0)
            for text in ('0 nan 1','0 0 1','0 440 -1','2 440 1\n1 440 1','0 440 1 2'):
                p.write_text(text)
                with self.assertRaises(ValueError):parse_notes(p)
    def test_overlap_repair_is_bounded_and_recorded(self):
        ns=[dict(index=0,onset=0,hz=440,duration=.501,pitch=69,cents=0),dict(index=1,onset=.5,hz=440,duration=.5,pitch=69,cents=0)]
        es=event_rows(ns,'violin');self.assertEqual(es[0]['overlap_repair_frames'],24);self.assertEqual(es[0]['duration_frames'],12000)
        ns[0]['duration']=.51
        with self.assertRaises(ValueError):event_rows(ns,'violin')
        ns[0]['pitch']=10
        with self.assertRaises(ValueError):event_rows(ns,'violin')
    def test_excerpt_is_note_boundary_within_declared_window(self):
        ns=[dict(onset=float(i),duration=.9) for i in range(30)];ns[19]['duration']=.5
        lo,hi,last=choose_excerpt(ns);self.assertEqual(last,19);self.assertEqual(hi,19.65);self.assertTrue(15<=hi-lo<=25)
        with self.assertRaises(ValueError):choose_excerpt(ns[:5])
    def test_missing_archive_members_fail_without_extracting_extra_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'a.tar'
            with tarfile.open(archive,'w') as tar:
                m=tarfile.TarInfo('../escape');m.size=3;tar.addfile(m,io.BytesIO(b'bad'))
            with self.assertRaises(ValueError):acquire(archive,root/'out')
            self.assertFalse((root/'escape').exists());self.assertEqual(list((root/'out').iterdir()),[])

    def test_constant_cent_adjustment_from_onset_on_repeated_notes(self):
        import numpy as np
        from unittest.mock import patch
        from submediant.bowed_contact import ContactState,BowedContactSource
        from submediant.bowed_physics import scratch_model,definition
        from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
        from submediant.phrase_directions import BeatClock,PerformanceMode
        from submediant.performance_model import BendPoint
        from submediant.bowed_continuity import ContinuousBowedOptions,phase_span
        model=ContactState.initial(scratch_model('violin'),False,False).compile();d=definition(model)
        notes=tuple(BowedNote('n'+str(i),i*6000,2400,69,.7,'melody',bends=(BendPoint(0,cents/100),),bow=BowTechnique(string='string-3')) for i,cents in enumerate((18.,-14.)))
        resolved=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)).resolve(d,notes,(),BeatClock(120))
        seen=[]
        def capture(frequencies,state):
            seen.append(frequencies.copy());return phase_span(frequencies,state)
        with patch('submediant.bowed_continuity.phase_span',side_effect=capture):
            BowedContactSource(d,d.strings[2],ContinuousBowedOptions()).process(resolved,{},12000)
        expected=[440*2**(c/1200) for c in (18.,-14.)]
        self.assertTrue(seen)
        for frequencies in seen:self.assertTrue(any(np.allclose(frequencies,hz,rtol=1e-14,atol=0) for hz in expected))
        for hz in expected:self.assertTrue(any(abs(x[0]-hz)<1e-10 for x in seen))

    def test_compiled_studio_replay_matches_component_and_crop(self):
        import numpy as np
        from pyiv import get_injector
        from scripts.urmp_phrase_study import studio_replay
        from submediant.bowed_contact import BowedContactConfig
        from scripts.bowed_contact_study import ContactStudyConfig
        from submediant.bowed_contact import ContactState
        from submediant.bowed_physics import scratch_model,definition
        from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
        from submediant.phrase_directions import BeatClock,PerformanceMode
        from submediant.bowed_dsp import BowedInstrumentFactory
        from submediant.audio_component import BlockOptions
        class Tiny(BowedContactConfig):
            def get_block_options(self):return BlockOptions(137)
            def get_bowed_interpretation_options(self):return BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)
        d=definition(ContactState.initial(scratch_model('violin'),False,False).compile())
        notes=(BowedNote('n',1200,2400,69,.7,'melody',bow=BowTechnique(string='string-3')),)
        class Study(ContactStudyConfig):
            def configure(self):
                super().configure();self.register_instance(BowedInterpretationOptions,BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        injector=get_injector(Study());resolved=injector.inject(BowedPerformer).resolve(d,notes,(),BeatClock(120))
        expected=injector.inject(BowedInstrumentFactory).create(d).process(resolved,{},12000).outputs['out']
        with tempfile.TemporaryDirectory() as tmp:actual=studio_replay(d,notes,12000,Tiny,Path(tmp))
        np.testing.assert_array_equal(expected,actual);np.testing.assert_array_equal(expected[1000:6000],actual[1000:6000])
