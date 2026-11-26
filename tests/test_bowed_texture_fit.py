"""Conditional objective, linear cache and split integrity checks."""
import unittest
import numpy as np
from pyiv import get_injector
from dataclasses import replace
from submediant.bowed_texture_fit import TextureObjective, TextureFitOptions, aggregate
from scripts.bowed_texture_study import TextureStudyConfig, controls_and_inventory, guarded, require_qualified
from submediant.bowed_texture import TextureCarrier, TextureBowedModel, ContactTexture
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model, definition
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.bowed_dsp import BowedInstrumentFactory, ContactNoiseFactory
from submediant.phrase_directions import BeatClock, PerformanceMode

class TextureFitTests(unittest.TestCase):
    def setUp(self):
        self.o=TextureObjective(TextureFitOptions());t=np.arange(5760)/24000
        self.base=.1*np.sin(2*np.pi*440*t)
        self.unit=np.random.default_rng(3).normal(0,.02,(3,len(t)))
        self.row=dict(start_frame=2400,stop_frame=8160,hz=440)
        self.f0=np.column_stack([np.arange(2400,8160,240),np.full(24,440.)])
    def test_complex_cache_matches_waveform_before_power(self):
        gains=(.2,.7,1.3);x=self.base.copy();z=self.o.transform(self.base)
        for gain,b in zip(gains,self.unit):x+=gain*b;z+=gain*self.o.transform(b)
        np.testing.assert_allclose(z,self.o.transform(x),atol=2e-14)
        target=self.o.prepare(x,self.row,self.f0,.15)
        score=self.o.compare(x,z,target)
        self.assertLess(score['loss'],1e-25)
        wrong=self.o.compare(self.base,self.o.transform(self.base),target)
        self.assertGreater(wrong['loss'],.01)
    def test_fixed_scale_and_missing_features_are_explicit(self):
        x=self.base+self.unit[0];target=self.o.prepare(x,self.row,self.f0,.15)
        self.assertGreater(self.o.compare(x*2,self.o.transform(x*2),target)['loss'],.1)
        zero=np.zeros(len(x));result=self.o.compare(zero,self.o.transform(zero),target)
        self.assertIn('intermittency',result['terms']);self.assertTrue(np.isfinite(result['loss']))
        missing=self.f0.copy();missing[:,1]=0
        target=self.o.prepare(x,self.row,missing,.15);result=self.o.compare(x,self.o.transform(x),target)
        self.assertEqual(result['off_eligible_frames'],0);self.assertNotIn('off',result['terms'])
    def test_grouped_split_and_full_support(self):
        notes=[];expressions=[];series=[]
        for i in range(16):
            start=i*24000
            notes.append(dict(index=i,start_frame=start,duration_frames=20000,pitch=69,string='string-2',hz=440))
            expressions.append(dict(index=i,amplitude={'points':[{'at':0,'level':1},{'at':1,'level':1}]},bends=[{'offset_frames':0,'semitones':0}]))
            for frame in range(start,start+20000,240):
                series.append(dict(frame=frame,note_ids=[str(i)],rise_index=(frame-start)/20000,usable=True,phase='interior' if frame-start>1920 else 'attack',energy_db=-20))
        result=controls_and_inventory(dict(start_frame=0,notes=notes),dict(notes=expressions),dict(timeseries=series))
        fit={r['note_id'] for r in result['windows'] if r['role']=='fit'};val={r['note_id'] for r in result['windows'] if r['role']=='validation'}
        self.assertFalse(fit&val);self.assertEqual(val,{8,9,10,11})
        for r in result['windows']:
            n=notes[r['note_id']];self.assertGreaterEqual(r['start_frame'],n['start_frame']);self.assertLessEqual(r['stop_frame'],n['start_frame']+n['duration_frames'])
        for c in result['controls']:
            self.assertLessEqual(len(c['contact']['points']),16)
            self.assertEqual(c['contact']['points'][0]['at'],0);self.assertEqual(c['contact']['points'][-1]['at'],1)
    def test_guard_and_config_substitution(self):
        baseline=dict(harmonic_error=1.,low_bite_max_power_ratio=1.)
        self.assertTrue(guarded(baseline,baseline))
        self.assertFalse(guarded(dict(baseline,harmonic_error=1.2),baseline))
        self.assertFalse(guarded(dict(baseline,low_bite_max_power_ratio=2.1),baseline))
        require_qualified(dict(guard_passed=True,summary=baseline),baseline)
        with self.assertRaises(ValueError):require_qualified(dict(guard_passed=False,summary=baseline),baseline)
        with self.assertRaises(ValueError):require_qualified(dict(guard_passed=True,summary=dict(baseline,low_bite_max_power_ratio=2.1)),baseline)
        class Objective(TextureObjective):pass
        class Carrier(TextureCarrier):pass
        class Custom(TextureStudyConfig):
            def get_texture_objective_class(self):return Objective
            def get_texture_carrier_class(self):return Carrier
        inj=get_injector(Custom());self.assertIsInstance(inj.inject(TextureObjective),Objective)
        self.assertIsInstance(inj.inject(ContactNoiseFactory).carrier,Carrier)
    def test_zero_contact_retains_native_tonal_body_waveform(self):
        inj=get_injector(TextureStudyConfig());factory=inj.inject(BowedInstrumentFactory)
        seed=ContactState.initial(scratch_model('viola'),False,False).compile()
        texture=TextureBowedModel.from_contact(seed,ContactTexture(band_gains=(0,0,0)))
        n=BowedNote('n',0,4000,60,.7,'m',bow=BowTechnique(string='string-2'))
        performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        waves=[]
        for m in (replace(seed,bite=0),texture):
            d=definition(m);notes=performer.resolve(d,(n,),(),BeatClock(120));waves.append(factory.create(d).process(notes,{},12000).outputs['out'])
        np.testing.assert_array_equal(*waves)
