"""Six real string voices and additive, finite pickup processing."""
from submediant.equipment_dsp import GuitarStringFactory
from dataclasses import replace
import unittest
import numpy as np
from submediant.component_model import SignalRef,Presentation
from submediant.equipment_model import GuitarDefinition
from submediant.equipment_dsp import GuitarFactory,PickupTone
from submediant.performance_model import Note
from submediant import guitar_parameters as gp


class SixStringGuitarTests(unittest.TestCase):
    def test_six_voices_are_isolated_and_their_actual_outputs_sum(self):
        d=GuitarDefinition('g','Guitar')
        notes=tuple(Note(f'n{i}',i*200,500,d.tuning[i].as_int()+5,.5,f'string-{i+1}') for i in range(6))
        result=GuitarFactory(GuitarStringFactory()).create(d).process(notes,{},12000)
        signals=[result.internal[SignalRef(('g','strings',f'string-{i+1}'),'out')] for i in range(6)]
        self.assertTrue(all(np.any(s) for s in signals))
        bank=result.internal[SignalRef(('g','strings'),'out')]
        self.assertTrue(np.array_equal(bank,sum(signals)))
        self.assertTrue(np.array_equal(bank,result.outputs['out']))
        solo=GuitarFactory(GuitarStringFactory()).create(d).process(notes[:1],{},12000)
        self.assertTrue(np.array_equal(signals[0],solo.internal[SignalRef(('g','strings','string-1'),'out')]))
        self.assertFalse(np.any(solo.internal[SignalRef(('g','strings','string-2'),'out')]))
        both=GuitarFactory(GuitarStringFactory()).create(replace(d,bridge_volume=10)).process(notes,{},12000)
        self.assertTrue(np.array_equal(both.outputs['out'],2*bank))
        self.assertTrue(all(c.children_presentation is Presentation.COMPACT for c in d.component.children[0].children if c.id.startswith('string-')))

    def test_pickup_tone_bypass_volume_and_finite_tail(self):
        impulse=np.zeros(100);impulse[0]=1
        def process(volume,tone,neck=True):
            return PickupTone(gp.PICKUP.bind(volume),gp.PICKUP.bind(tone),neck).process((),{'in':impulse},100).outputs['out']
        self.assertTrue(np.array_equal(process(10,10),impulse))
        self.assertTrue(np.array_equal(process(5,10),impulse*.5))
        self.assertFalse(np.any(process(0,0)))
        filtered=process(10,0)
        self.assertTrue(np.all(filtered[:64]>0));self.assertFalse(np.any(filtered[64:]))
        self.assertFalse(np.array_equal(filtered,process(10,0,False)))
        d=GuitarDefinition('g','Guitar')
        self.assertEqual(replace(d,neck_tone=0).tail_frames,d.tail_frames+63)

    def test_zero_velocity_slide_preserves_existing_excitation(self):
        from submediant.equipment_dsp import StringGenerators
        d=GuitarDefinition('g','Guitar',pluck_strength=.2)
        first=Note('a',0,1000,60,.5,'string-4')
        second=Note('b',1000,1000,65,0,'string-4',slide_from='a')
        quiet=StringGenerators(d).render((first,second),2000)
        loud=StringGenerators(d).render((first,replace(second,velocity=.9)),2000)
        self.assertTrue(np.any(quiet[1000:]))
        self.assertTrue(np.array_equal(quiet,loud))

    def test_muted_pickup_filter_does_not_extend_output(self):
        d=GuitarDefinition('g','Guitar')
        self.assertEqual(replace(d,bridge_tone=0).tail_frames,d.tail_frames)
