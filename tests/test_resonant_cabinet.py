"""Finite cabinet body resonance, gain semantics and plucked-note dynamics."""
from submediant.equipment_dsp import GuitarStringFactory
from dataclasses import replace
import unittest
import numpy as np

from submediant.equipment_model import CabinetDefinition,CabinetMode,GuitarDefinition
from submediant.equipment_dsp import CabinetFactory,StringGenerators
from submediant.performance_model import Note
from submediant.component_model import SignalRef


class ResonantCabinetTests(unittest.TestCase):
    def test_no_modes_preserves_fir_exactly_and_modes_really_ring(self):
        dry=CabinetDefinition('cab','Cabinet');impulse=np.zeros(24000);impulse[0]=1
        result=CabinetFactory().create(dry).process((),{'in':impulse},24000)
        self.assertTrue(np.array_equal(result.outputs['out'],np.convolve(impulse,[v.as_dsp_float() for v in dry.taps])[:24000]))
        wet=replace(dry,modes=(CabinetMode('body',330,.4,.8),))
        result=CabinetFactory().create(wet).process((),{'in':impulse},24000)
        resonance=result.internal[SignalRef(('cab','resonance'),'out')]
        self.assertTrue(np.any(abs(resonance[2400:4800])>1e-8))
        self.assertLess(np.max(abs(resonance[9600:])),1e-15)
        self.assertEqual(wet.tail_frames,9599)
        self.assertTrue(np.allclose(result.outputs['out'],result.internal[SignalRef(('cab','filter'),'out')]+resonance))
        # Per-mode response gain is explicit; the dry branch is never normalized away.
        doubled=CabinetFactory().create(replace(wet,modes=(replace(wet.modes[0],gain=1.6),))).process((),{'in':impulse},24000)
        self.assertTrue(np.allclose(doubled.internal[SignalRef(('cab','resonance'),'out')],2*resonance))

    def test_modes_validate_numeric_bounds(self):
        for values in (('body',0,.4,.8),('body',12000,.4,.8),('body',330,float('nan'),.8),('body',330,.4,True)):
            with self.subTest(values=values),self.assertRaises(ValueError): CabinetMode(*values)

    def test_plucked_note_rms_and_upper_partials_decay(self):
        d=GuitarDefinition('g','Guitar',decay_seconds=1.2,pluck_strength=.2,harmonic_decay_seconds=.4)
        note=Note('n',0,36000,69,.8,'string-5')
        audio=StringGenerators(d).render((note,),36000)
        early=audio[2400:4800];late=audio[28800:31200]
        self.assertLess(np.sqrt(np.mean(late**2)),np.sqrt(np.mean(early**2))*.5)
        early_spectrum=abs(np.fft.rfft(early));late_spectrum=abs(np.fft.rfft(late))
        self.assertLess(late_spectrum[88]/late_spectrum[44],early_spectrum[88]/early_spectrum[44])

    def test_modal_frequency_gain_and_t60_match_the_configuration(self):
        from submediant.equipment_dsp import ModalResonator
        mode=CabinetMode('body',330,.4,.8);kernel=ModalResonator(mode).kernel
        time=np.arange(len(kernel))/24000
        gain=abs(np.sum(kernel*np.exp(-2j*np.pi*330*time)))
        self.assertAlmostEqual(gain,.8,places=10)
        spectrum=abs(np.fft.rfft(kernel,65536));peak=np.argmax(spectrum)*24000/65536
        self.assertLess(abs(peak-330),3)
        first=np.sqrt(np.mean(kernel[960:1680]**2));later=np.sqrt(np.mean(kernel[5760:6480]**2))
        self.assertAlmostEqual(later/first,10**(-3*.2/.4),places=9)

    def test_zero_modal_gain_and_slide_excitation_age_are_preserved(self):
        from submediant.equipment_dsp import ModalResonator,frequency
        from submediant.performance_model import BendPoint
        self.assertFalse(np.any(ModalResonator(CabinetMode('silent',330,.4,0)).kernel))
        d=GuitarDefinition('g','Guitar',pluck_strength=.2,harmonic_decay_seconds=.5)
        first=Note('a',0,1200,60,.8,'string-4',bends=(BendPoint(0,4),))
        second=Note('b',1200,1200,64,.8,'string-4',slide_from='a')
        audio=StringGenerators(d).render((first,second),2400)
        offsets=np.arange(1200);age=1200+offsets
        phase=2*np.pi*frequency(64)*(1200+offsets)/24000
        from submediant.equipment_dsp import GuitarDSPParameters
        d=GuitarDSPParameters.from_definition(d)
        pluck=lambda t: 1-d.pluck_strength+d.pluck_strength*np.exp(-t/(24000*d.pluck_decay_seconds))
        terminal=d.level*.8*np.exp(-1199/(24000*d.decay_seconds))*pluck(1199)
        envelope=terminal*np.exp(-offsets/(24000*d.decay_seconds))*pluck(age)/pluck(1200)
        expected=np.zeros(1200)
        for ratio,level in ((1,1),(2,d.octave_up_level),(.5,d.sub_octave_level),(3,d.brightness*.12),(4,d.fourth_harmonic_level)):
            expected+=level*np.sin(phase*ratio)*np.exp(-max(0,ratio-1)*age/(24000*d.harmonic_decay_seconds))
        self.assertTrue(np.allclose(audio[1200:],expected*envelope,atol=1e-12,rtol=1e-12))
