"""Observable-expression decomposition, quality gates and actual runtime controls."""
import unittest
import numpy as np
from scripts.urmp_expression_study import ObservationOptions,PerformanceObserver,compress_curve,modulation,ObservationConfig

class URMPExpressionTests(unittest.TestCase):
    def setUp(self):
        from pyiv import get_injector
        self.observer=get_injector(ObservationConfig()).inject(PerformanceObserver)
    def event(self,start=0,duration=48000,index=0):return dict(index=index,start_frame=start,duration_frames=duration,hz=440.,cents=0.,pitch=69)
    def test_modulation_vs_slow_fade_and_short_attack(self):
        t=np.arange(200)*.01
        self.assertEqual(modulation(-6*t,.01,.5)['status'],'unresolved')
        detected=modulation(2*np.sin(2*np.pi*6*t),.01,.5)
        self.assertEqual(detected['status'],'candidate');self.assertAlmostEqual(detected['rate_hz'],6)
        self.assertEqual(modulation(np.array([-30,-12,0,-3,-8,-20]),.01,.5)['status'],'unresolved')
    def test_audio_beating_is_only_an_am_candidate(self):
        t=np.arange(48000)/24000;y=.2*np.sin(2*np.pi*440*t)+.08*np.sin(2*np.pi*446*t)
        f0=np.column_stack([np.arange(0,2,.01),np.full(200,440.)]);r=self.observer.analyze(y,[self.event()],0,f0)
        am=r['notes'][0]['evidence']['amplitude_modulation'];self.assertEqual(am['status'],'candidate');self.assertIn('not identification',am['qualification'])
    def test_rest_separates_local_energy_baselines(self):
        t=np.arange(72000)/24000;y=np.sin(2*np.pi*440*t);y[:24000]*=.1;y[24000:48000]=0;y[48000:]*=.8
        events=[self.event(duration=24000),self.event(48000,24000,1)]
        c,rms,db,base,residual,active=self.observer.envelope(y,events,0)
        for region in ((c>5000)&(c<19000),(c>53000)&(c<67000)):self.assertLess(abs(float(np.median(residual[region]))),.1)
        self.assertTrue(np.isnan(base[(c>25000)&(c<47000)]).all())
    def test_invalid_f0_gap_rejects_before_coverage(self):
        t=np.arange(0,2,.01);f=np.full(len(t),440.);f[70:100]=880.
        points,r=self.observer.pitch(self.event(),np.column_stack([t,f]));self.assertEqual(r['status'],'fallback');self.assertEqual(len(points),1);self.assertGreater(r['largest_gap_seconds'],.3)
        f[:]=440*2**(12*np.sin(2*np.pi*5*t)/1200)
        points,r=self.observer.pitch(self.event(),np.column_stack([t,f]));self.assertEqual(r['status'],'tracked');self.assertLessEqual(len(points),64);self.assertLess(r['compression_cents']['max_error'],1.1)
    def test_knot_budget_reports_unrepresented_modulation(self):
        x=np.linspace(0,1,301);y=.6+.3*np.sin(2*np.pi*18*x)
        chosen,error=compress_curve(x,y,16,.015);self.assertEqual(len(chosen),16);self.assertGreater(error['max_error'],.15)
    def test_owning_config_hook_is_used(self):
        from pyiv import get_injector
        class Alternate(PerformanceObserver):pass
        class Config(ObservationConfig):
            def get_observer_class(self):return Alternate
        self.assertIsInstance(get_injector(Config()).inject(PerformanceObserver),Alternate)
    def test_runtime_amplitude_scales_pitched_noise_body_together(self):
        from pyiv import get_injector
        from dataclasses import replace
        from submediant.bowed_contact import ContactState
        from submediant.bowed_physics import scratch_model,definition
        from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
        from submediant.bowed_amplitude import BowAmplitudeShape,AmplitudePoint
        from submediant.bowed_dsp import BowedInstrumentFactory
        from submediant.phrase_directions import BeatClock,PerformanceMode
        d=definition(ContactState.initial(scratch_model('violin'),False,False).compile())
        n=BowedNote('n',0,6000,69,.7,'melody',bow=BowTechnique(string='string-3'))
        performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE));factory=get_injector(ObservationConfig()).inject(BowedInstrumentFactory)
        def render(note):return factory.create(d).process(performer.resolve(d,(note,),(),BeatClock(120)),{},12000).outputs['out']
        a=render(n);b=render(replace(n,bow=replace(n.bow,amplitude=BowAmplitudeShape((AmplitudePoint(0,.5),AmplitudePoint(1,.5))))))
        np.testing.assert_array_equal(b,.5*a)

    def test_f0_timestamp_rounding_cannot_escape_note_end(self):
        n=self.event(start=2400,duration=19200);t=np.arange(.1,.901,.01)
        # A binary floating representation just below the exclusive end still rounds to it.
        t[-1]=.9-1e-16;f0=np.column_stack([t,np.full(len(t),440.)])
        points,report=self.observer.pitch(n,f0);self.assertEqual(report['status'],'tracked')
        self.assertTrue(all(0<=p['offset_frames']<19200 for p in points))
        self.assertEqual(points[-1]['offset_frames'],19199)
