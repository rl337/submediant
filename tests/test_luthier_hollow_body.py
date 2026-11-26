import unittest
from dataclasses import replace
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.bowed_physics import scratch_model,definition
from submediant.bowed_contact import ContactState
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
from submediant.phrase_directions import PerformanceMode,BeatClock
from submediant.audio_component import BlockOptions
from submediant.luthier_body_response import BodyResponseOptions,ResponseMode,ReducedBowedBody
from submediant.luthier_hollow_body import CavityProxy,HollowBodyOptions,HollowBowedBody,HollowBodyFactory,ReflectionProxy
from scripts import luthier_hollow_study as study


class HollowBodyTests(unittest.TestCase):
    def setUp(self):
        self.model=ContactState.initial(scratch_model('violin'),False,False).compile();self.d=definition(self.model)
        self.base=BodyResponseOptions(2,(ResponseMode(700,.04,-.25),))
        self.x=np.random.default_rng(41).normal(0,.1,24000)

    def test_continuous_discrete_response_decoupling_and_stability(self):
        f=np.linspace(20,5000,1000)
        for k in (0,.2,.4):
            c=CavityProxy(coupling=k);sos,e=c.compile();num,den=c.continuous()
            expected=signal.freqs(num,den,worN=2*24000*np.tan(np.pi*f/24000))[1]/e['rawPeak']
            actual=signal.sosfreqz(sos,worN=f,fs=24000)[1]
            np.testing.assert_allclose(actual,expected,rtol=1e-10,atol=1e-11)
            self.assertTrue(np.all(abs(signal.sos2zpk(sos)[1])<1))
            dense=abs(signal.sosfreqz(sos,worN=np.linspace(0,12000,30000),fs=24000)[1])
            self.assertLessEqual(float(dense.max()),1.000001);self.assertGreater(float(dense.max()),.99)
        a=CavityProxy(coupling=0,air_hz=240,plate_weight=.25).compile()[0]
        b=CavityProxy(coupling=0,air_hz=320,plate_weight=.75).compile()[0]
        np.testing.assert_allclose(signal.sosfreqz(a,worN=f,fs=24000)[1],signal.sosfreqz(b,worN=f,fs=24000)[1],atol=1e-12,rtol=1e-12)

    def test_neutral_and_signed_state_block_parity(self):
        old=ReducedBowedBody(self.d,self.base).process((),{'in':self.x},len(self.x)).outputs['out']
        for opts in (HollowBodyOptions(self.base),HollowBodyOptions(self.base,.25,CavityProxy(coupling=.4),-.5)):
            body=HollowBowedBody(self.d,opts);whole=body.process((),{'in':self.x},len(self.x)).outputs['out']
            blocked=np.concatenate([b.outputs['out'] for b in body.audio_blocks((),{'in':self.x},len(self.x),BlockOptions(137))])
            np.testing.assert_array_equal(whole,blocked)
            np.testing.assert_array_equal(whole,body.process((),{'in':self.x},len(self.x)).outputs['out'])
            if opts.cavity is None:np.testing.assert_array_equal(whole,old)
            impulse=np.zeros(48000);impulse[0]=1
            y=body.process((),{'in':impulse},len(impulse)).outputs['out']
            self.assertTrue(np.isfinite(y).all());self.assertLess(abs(y[-240:]).max(),1e-12)
            self.assertEqual(HollowBodyOptions.parse(opts.payload()),opts)

    def test_native_cache_contact_and_synthetic_target(self):
        performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        notes=performer.resolve(self.d,(BowedNote('n',0,12000,67,.7,'m',bow=BowTechnique(string='string-2')),),(),BeatClock(120))
        def render(opts):return get_injector(study.config(opts)()).inject(BowedInstrumentFactory).create(self.d).process(notes,{},24000).outputs
        neutral=render(HollowBodyOptions(self.base));c=CavityProxy(coupling=.4);opts=HollowBodyOptions(self.base,.5,c,-.5);actual=render(opts)
        drive=neutral['pitched']*self.d.level.as_dsp_float();sos,_=c.compile()
        cached=neutral['out']-.5*drive-.5*signal.sosfilt(sos,drive)
        np.testing.assert_allclose(actual['out'],cached,rtol=0,atol=2e-14)
        np.testing.assert_array_equal(actual['bite'],neutral['bite'])
        target=study.prior.power(study.prior.transform(cached))
        neutral_loss=study.prior.loss(target,study.prior.power(study.prior.transform(neutral['out'])))
        correct_loss=study.prior.loss(target,study.prior.power(study.prior.transform(actual['out'])))
        self.assertLess(correct_loss,1e-20);self.assertGreater(neutral_loss,correct_loss+1e-5)
        self.assertNotEqual(HollowBodyFactory(opts).implementation_id,HollowBodyFactory(replace(opts,direct_gain=.75)).implementation_id)

    def test_room_timing_repeatability_and_strict_options(self):
        impulse=np.zeros(24000);impulse[0]=1
        for kind,first,last in [('early',288,2136),('diffuse',720,14399)]:
            r=ReflectionProxy(kind,.3,.25);h=r.impulse();y=r.apply(impulse)
            np.testing.assert_array_equal(y,r.apply(impulse))
            self.assertLess(abs(y[1:first]).max(),1e-14)
            self.assertLess(abs(y[last+1:]).max(),1e-14)
            self.assertGreater(abs(y[first:last+1]).max(),0)
            np.testing.assert_allclose(y[1:len(h)],.25*h[1:],rtol=0,atol=1e-14)
            self.assertLessEqual(float(abs(np.fft.rfft(h,262144)).max()),r.peak_upper_bound()+1e-14)
        np.testing.assert_array_equal(ReflectionProxy().apply(self.x),self.x)
        for args in ({'coupling':1},{'t60':0},{'plate_hz':float('nan')},{'plate_weight':0,'coupling':0}):
            with self.assertRaises(ValueError):CavityProxy(**args)
        with self.assertRaises(ValueError):HollowBodyOptions(direct_gain=1.1)
        with self.assertRaises(ValueError):HollowBodyOptions(cavity_gain=.5)
        with self.assertRaises(ValueError):HollowBodyOptions.parse({'base':{},'direct_gain':1,'cavity':None,'cavity_gain':0,'extra':1})


if __name__=='__main__':unittest.main()
