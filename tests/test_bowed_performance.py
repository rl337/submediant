"""Phrase semantics, playable assignments and instrument-specific interpretation."""
from dataclasses import replace
from pathlib import Path
import unittest
from submediant.bowed_performance import *
from submediant.bowed_equipment import CelloDefinition
from submediant.performance_model import MusicalSong,MusicalPart
from submediant.phrase_directions import *
from submediant.component_model import InstrumentFamily
ROOT=Path(__file__).resolve().parents[1]

class BowedPerformanceTests(unittest.TestCase):
    def test_authored_minute_and_resolved_score_are_separate(self):
        path=ROOT/'examples/performance/grain-and-ember.song.json';before=path.read_bytes();song=MusicalSong.load(path)
        self.assertEqual(song.duration_frames,60*RATE)
        self.assertEqual({p.profile for p in song.phrases},set(DirectionProfile))
        resolved=PerformanceInterpreter(BowedPerformer(BowedInterpretationOptions())).resolve(song,CelloDefinition('cello','Cello'),song.parts[0])[0]
        self.assertEqual([(n.id,n.start_frame,n.duration_frames,n.pitch,n.voice,n.bends) for n in resolved],[(n.id,n.start_frame,n.duration_frames,n.pitch,n.voice,n.bends) for n in song.parts[0].notes])
        self.assertTrue(any(n.crossing_from for n in resolved));self.assertTrue(any(n.contours for n in resolved))
        self.assertEqual(before,path.read_bytes())
    def test_clock_rounds_absolute_positions_and_phrase_scope_is_strict(self):
        self.assertEqual(BeatClock(120).frame(.5),6000)
        s=MusicalSong.load(ROOT/'examples/performance/grain-and-ember.song.json')
        for changes in (dict(tempo_bpm=None),dict(phrases=(s.phrases[0],replace(s.phrases[0],id='other'))),dict(phrases=(replace(s.phrases[0],parts=('missing',)),))):
            with self.subTest(changes=changes),self.assertRaises(ValueError):replace(s,**changes)
        with self.assertRaises(ValueError):replace(s.phrases[0],ramp_beats=20)
    def test_unplayable_double_stops_and_conflicting_strokes_fail(self):
        performer=BowedPerformer(BowedInterpretationOptions());d=CelloDefinition('c','Cello')
        a=BowedNote('a',0,1200,50,.5,'one',bow=BowTechnique(string='string-2',stroke='stroke'))
        b=BowedNote('b',0,1200,57,.5,'two',bow=BowTechnique(string='string-3',stroke='stroke'))
        self.assertEqual(len(performer.resolve(d,(a,b),(),BeatClock(120))),2)
        for bad in (replace(b,bow=replace(b.bow,string='string-4')),replace(b,bow=replace(b.bow,direction=BowDirection.UP)),replace(b,bow=replace(b.bow,string='string-2'))):
            with self.subTest(bad=bad),self.assertRaises(ValueError): performer.resolve(d,(a,bad),(),BeatClock(120))
        resolved=performer.resolve(d,(a,),(),BeatClock(120))
        with self.assertRaisesRegex(ValueError,'already'):performer.resolve(d,resolved,(),BeatClock(120))
    def test_held_note_gets_clipped_contour_without_retrigger(self):
        n=BowedNote('hold',0,48000,50,.5,'melody',bow=BowTechnique(string='string-2'))
        p=PhraseDirection('middle',DirectionProfile.AWKWARD,1,3,('part',),.8,.25)
        actual=BowedPerformer(BowedInterpretationOptions()).resolve(CelloDefinition('c','Cello'),(n,),(p,),BeatClock(120))[0]
        import numpy as np
        np.testing.assert_array_equal(actual.contours[0].weight(np.array([0,11999,12000,24000,36000,47999])),[0,0,0,1,0,0])

    def test_frame_empty_phrase_is_rejected(self):
        s=MusicalSong.load(ROOT/'examples/performance/grain-and-ember.song.json')
        p=PhraseDirection('tiny',DirectionProfile.GOAT,0,.000001,('cello',),.5,0)
        with self.assertRaisesRegex(ValueError,'quantization'):replace(s,phrases=(p,))
