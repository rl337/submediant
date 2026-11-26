import unittest
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from submediant.luthier_body_feed import BodyFeedOptions,FeedBody,FeedBodyFactory
from submediant.bowed_dsp import PassiveBowedBody,BowedInstrumentFactory
from submediant.bowed_physics import scratch_model,definition
from submediant.bowed_contact import ContactState
from submediant.bowed_source_response import SourceResponseModel,SourceResponse
from submediant.audio_component import BlockOptions
from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
from submediant.phrase_directions import PerformanceMode,BeatClock
from scripts.luthier_body_feed_study import config,stems,compensated,scalar,choose,ARMS
from scripts.bowed_source_response_study import SourceStudyConfig

class BodyFeedTests(unittest.TestCase):
    def setUp(self):
        self.model=SourceResponseModel.from_contact(ContactState.initial(scratch_model('violin'),False,False).compile(),SourceResponse())
        self.definition=definition(self.model)
        self.x=np.random.default_rng(471).normal(0,.1,12000)
    def test_exact_neutral_modes_and_block_parity(self):
        old=PassiveBowedBody(self.definition);expected=old.process((),{'in':self.x},len(self.x)).outputs['out']
        for cutoff in (1000,2000,4000,8000,None):
            body=FeedBody(self.definition,BodyFeedOptions(cutoff));whole=body.process((),{'in':self.x},len(self.x)).outputs['out']
            blocked=np.concatenate([b.outputs['out'] for b in body.audio_blocks((),{'in':self.x},len(self.x),BlockOptions(137))])
            np.testing.assert_array_equal(whole,blocked)
            for a,b in zip(body.filters,old.filters):
                for x,y in zip(a,b):np.testing.assert_array_equal(x,y)
            if cutoff==1000:np.testing.assert_array_equal(whole,expected)
            else:self.assertFalse(np.array_equal(whole,expected))
            self.assertTrue(np.isfinite(whole).all())
    def test_bypass_feed_is_identity_and_mute_is_zero(self):
        from scipy.signal import sosfilt
        body=FeedBody(self.definition,BodyFeedOptions(None))
        np.testing.assert_array_equal(sosfilt(body.feed,self.x),self.x)
        muted=FeedBody(self.definition,BodyFeedOptions(1000,0)).process((),{'in':self.x},len(self.x)).outputs['out']
        np.testing.assert_array_equal(muted,np.zeros(len(self.x)))
    def test_whole_native_compensation_and_direct_invariance(self):
        performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        notes=performer.resolve(self.definition,(BowedNote('n',0,4800,67,.7,'m',bow=BowTechnique(string='string-2')),),(),BeatClock(120))
        def render(options):return get_injector(config(options)()).inject(BowedInstrumentFactory).create(self.definition).process(notes,{},12000).outputs
        neutral=render(BodyFeedOptions());old=get_injector(SourceStudyConfig()).inject(BowedInstrumentFactory).create(self.definition).process(notes,{},12000).outputs
        np.testing.assert_array_equal(neutral['out'],old['out'])
        for cutoff in (2000,4000,8000,None):
            a,b,d=stems(render(BodyFeedOptions(cutoff)),self.definition)
            native=render(BodyFeedOptions(cutoff,.7))['out']
            np.testing.assert_allclose(native,compensated(a,b,.7),rtol=0,atol=2e-14)
            np.testing.assert_array_equal(d,(neutral['pitched']+neutral['bite'])*self.definition.level.as_dsp_float())
        _,_,direct=stems(neutral,self.definition);np.testing.assert_array_equal(render(BodyFeedOptions(1000,0))['out'],direct)
    def test_options_scalar_and_selection(self):
        for options in (BodyFeedOptions(),BodyFeedOptions(None,.5)):
            self.assertEqual(BodyFeedOptions.parse(options.payload()),options)
        for bad in (0,12000,float('nan')):
            with self.assertRaises(ValueError):BodyFeedOptions(bad)
        with self.assertRaises(ValueError):BodyFeedOptions.parse({'cutoff_hz':1000,'body_multiplier':1,'extra':0})
        self.assertEqual(scalar(4,16),.5);self.assertEqual(scalar(0,0,True),1);self.assertIsNone(scalar(0,0));self.assertIsNone(scalar(1000,1))
        self.assertEqual(choose({n:1 for n in ARMS}),'1000')
        self.assertNotEqual(FeedBodyFactory(BodyFeedOptions()).implementation_id,FeedBodyFactory(BodyFeedOptions(None)).implementation_id)
