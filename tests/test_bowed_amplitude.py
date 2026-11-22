"""Amplitude is authored per stroke, not restarted at every slurred pitch."""
from dataclasses import replace
import unittest
import numpy as np
from submediant.bowed_amplitude import *
from submediant.bowed_performance import *
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_dsp import BowedStringAudio
from submediant.phrase_directions import BeatClock


class BowedAmplitudeTests(unittest.TestCase):
    def test_shape_validation_and_immutable_points(self):
        points=[AmplitudePoint(0,.5),AmplitudePoint(1,.2)];shape=BowAmplitudeShape(points);points.clear()
        self.assertEqual(len(shape.points),2)
        for points in ((AmplitudePoint(.1,.5),AmplitudePoint(1,1)),(AmplitudePoint(0,1),AmplitudePoint(0,.5),AmplitudePoint(1,1))):
            with self.assertRaises(ValueError):BowAmplitudeShape(points)
        for at,level in ((float('nan'),.5),(.5,1.01),(.1234,.5)):
            with self.subTest(at=at,level=level),self.assertRaises(ValueError):AmplitudePoint(at,level)
    def test_unequal_slurred_notes_and_crossings_share_one_clock(self):
        a=BowedNote('a',0,1200,50,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR))
        b=BowedNote('b',1200,4800,57,.6,'m',bow=BowTechnique(string='string-3',stroke='s',style=BowStyle.SLUR))
        notes=BowedPerformer(BowedInterpretationOptions()).resolve(CelloDefinition('c','Cello'),(a,b),(),BeatClock(120))
        self.assertIs(notes[0].amplitude,notes[1].amplitude)
        self.assertEqual(notes[1].amplitude.start,0);self.assertEqual(notes[1].amplitude.stop,6000)
        self.assertEqual(notes[1].amplitude.values(np.array([1200]))[0],1)
        np.testing.assert_array_equal(notes[1].amplitude.values(np.array([0,1200,5400,6000])),[.65,1,.45,.35])
    def test_explicit_stroke_shape_wins_and_conflicts_fail(self):
        flat=BowAmplitudeShape.flat();a=BowedNote('a',0,1200,50,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR,amplitude=flat))
        b=BowedNote('b',1200,1200,53,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR))
        performer=BowedPerformer(BowedInterpretationOptions());d=CelloDefinition('c','Cello')
        self.assertEqual(performer.resolve(d,(a,b),(),BeatClock(120))[1].amplitude.shape,flat)
        with self.assertRaisesRegex(ValueError,'Conflicting'):performer.resolve(d,(a,replace(b,bow=replace(b.bow,amplitude=BowAmplitudeShape.shaped()))),(),BeatClock(120))
        with self.assertRaises(ValueError):BowTechnique(excitation=Excitation.PIZZICATO,amplitude=flat)
    def test_long_note_has_settling_and_pizzicato_is_unchanged(self):
        d=CelloDefinition('c','Cello');n=BowedNote('hold',0,60000,50,.65,'m',bow=BowTechnique(string='string-2'))
        values=[]
        for shape in (BowAmplitudeShape.flat(),BowAmplitudeShape.shaped()):
            notes=BowedPerformer(BowedInterpretationOptions(amplitude_shape=shape)).resolve(d,(n,),(),BeatClock(120))
            values.append(BowedStringAudio(d,d.strings[1]).process(notes,{},60000).outputs['pitched'])
        rms=lambda x,a,b:np.sqrt(np.mean(x[a:b]**2))
        self.assertLess(abs(20*np.log10(rms(values[0],48000,54000)/rms(values[0],12000,18000))),.1)
        self.assertLess(20*np.log10(rms(values[1],48000,54000)/rms(values[1],12000,18000)),-5)
        n=replace(n,id='pluck',duration_frames=6000,bow=BowTechnique(string='string-2',excitation=Excitation.PIZZICATO))
        rendered=[]
        for shape in (BowAmplitudeShape.flat(),BowAmplitudeShape.shaped()):
            notes=BowedPerformer(BowedInterpretationOptions(amplitude_shape=shape)).resolve(d,(n,),(),BeatClock(120))
            rendered.append(BowedStringAudio(d,d.strings[1]).process(notes,{},12000).outputs['out'])
        np.testing.assert_array_equal(*rendered)
    def test_short_long_and_zero_strength_envelopes(self):
        for frames in (4800,120000):
            env=ResolvedBowAmplitude(0,frames,BowAmplitudeShape.shaped())
            self.assertEqual(env.values(np.array([frames//5]))[0],1)
        d=CelloDefinition('c','Cello');n=BowedNote('silent',0,1200,50,0,'m',bow=BowTechnique(string='string-2'))
        notes=BowedPerformer(BowedInterpretationOptions()).resolve(d,(n,),(),BeatClock(120))
        self.assertFalse(np.any(BowedStringAudio(d,d.strings[1]).process(notes,{},1500).outputs['out']))

    def test_stroke_ids_and_overrides_are_scoped_to_each_performed_part(self):
        d=CelloDefinition('c','Cello');performer=BowedPerformer(BowedInterpretationOptions())
        notes=(BowedNote('same-note',0,1200,50,.6,'m',bow=BowTechnique(string='string-2',stroke='same-stroke',amplitude=BowAmplitudeShape.flat())),)
        first=performer.resolve(d,notes,(),BeatClock(120))
        second_notes=(replace(notes[0],duration_frames=2400,bow=replace(notes[0].bow,amplitude=BowAmplitudeShape.shaped())),)
        second=performer.resolve(d,second_notes,(),BeatClock(120))
        self.assertEqual(first[0].amplitude.stop,1200);self.assertEqual(second[0].amplitude.stop,2400)
        self.assertNotEqual(first[0].amplitude.shape,second[0].amplitude.shape)
