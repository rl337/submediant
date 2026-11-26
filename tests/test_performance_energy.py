"""Shared diagnostic contracts independent of instrument synthesis/fitting."""
import unittest,time,json
import numpy as np
from pyiv import get_injector
from submediant.performance_energy import EnergyOptions,EnergySpan,PerformanceEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer,TimbreAnalysisConfig

class PerformanceEnergyTests(unittest.TestCase):
    def setUp(self):self.a=PerformanceEnergyAnalyzer(EnergyOptions());self.t=np.arange(72000)/24000
    def test_silence_short_context_and_compact_default(self):
        r=self.a.analyze(np.zeros(12000));self.assertEqual(r['status'],'insufficient-signal-or-activity');self.assertIsNone(r['residualDbPercentiles']);json.dumps(r,allow_nan=False)
        r=self.a.analyze(.1*np.sin(2*np.pi*440*self.t[:12000]));self.assertEqual(r['status'],'short-context');self.assertNotIn('timeseries',r);self.assertLess(r['effectiveBaselineSupportSeconds']['max'],.6)
    def test_unavailable_annotations_differ_from_explicit_empty(self):
        x=.1*np.sin(2*np.pi*440*self.t)
        self.assertGreater(self.a.analyze(x)['activityCoverage'],.9);self.assertEqual(self.a.analyze(x,())['activityCoverage'],0)
    def test_overlap_union_not_double_weighted_and_attribution_flagged(self):
        x=.1*np.sin(2*np.pi*440*self.t)
        a=self.a.measure(x,(EnergySpan('one',0,72000),));b=self.a.measure(x,(EnergySpan('a',0,48000),EnergySpan('b',24000,72000)))
        np.testing.assert_array_equal(a.baseline,b.baseline)
        self.assertTrue(all(n['overlappingAnnotations'] for n in self.a.analyze(x,(EnergySpan('a',0,48000),EnergySpan('b',24000,72000)))['noteObservations']))
    def test_rest_context_and_unresolved_noise_floor(self):
        x=.1*np.sin(2*np.pi*440*self.t);x[24000:48000]=0;x[48000:]*=4
        r=self.a.analyze(x,(EnergySpan('a',0,24000),EnergySpan('b',48000,72000)),include_series=True)
        for n in r['noteObservations']:self.assertLess(abs(n['interiorRelativeToLocalDb']),.15)
        self.assertLess(r['effectiveBaselineSupportSeconds']['max'],1.1)
        self.assertEqual(self.a.analyze(np.full(12000,1e-8))['status'],'insufficient-signal-or-activity')
    def test_injected_energy_is_additive_to_existing_timbre(self):
        class Marker(PerformanceEnergyAnalyzer):
            def analyze(self,*a,**kw):return {'marker':True}
        class Custom(TimbreAnalysisConfig):
            def get_energy_analyzer_class(self):return Marker
        x=.1*np.sin(2*np.pi*440*self.t[:12000]);args=dict(sample_rate=24000,fundamental_hz=440,partial_ratios=(1,2))
        a=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer).analyze(x,**args).report()
        b=get_injector(Custom()).inject(InstrumentTimbreAnalyzer).analyze(x,**args).report()
        self.assertEqual(b.pop('energyContext'),{'marker':True});self.assertIn('residualDbPercentiles',a.pop('energyContext'));self.assertEqual(a,b)
    def test_urmp_delegates_same_measurement(self):
        from scripts.urmp_expression_study import ObservationConfig,PerformanceObserver
        x=.1*np.sin(2*np.pi*440*self.t);events=[dict(index=0,start_frame=2400,duration_frames=48000)]
        observer=get_injector(ObservationConfig()).inject(PerformanceObserver);c,rms,db,baseline,residual,active=observer.envelope(x,events,0)
        direct=self.a.measure(x,(EnergySpan('0',2400,50400),));np.testing.assert_array_equal(rms,direct.rms);np.testing.assert_array_equal(residual,direct.residual_db)
    def test_representative_cost_and_report_size(self):
        start=time.monotonic();x=.1*np.sin(2*np.pi*440*np.arange(24*24000)/24000)
        self.a.analyze(x)
        for _ in range(30):r=self.a.analyze(x[:24000])
        self.assertLess(len(json.dumps(r)),4000);self.assertLess(time.monotonic()-start,10)
