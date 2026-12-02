"""Numerical and lifecycle qualification of retained-only levels, spectra and correlation."""
from dataclasses import replace
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import numpy as np
from submediant.observation_plan_model import *
from submediant.observation_bundle import ObservationBundle,ObservationBundleConfig
from submediant.observation_analysis import ObservationAnalysisOptions,validate_metric
from test_observation_bundles import publish_fixture
from test_observation_planning import CASES
from support.observation_plan_cases import case_input
from submediant.production_audio import file_hash


class ObservationAnalysisTests(unittest.TestCase):
    def test_retained_numerics_cache_and_durable_clean_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            class Config(ObservationBundleConfig):
                def get_analysis_options(self):return ObservationAnalysisOptions(root/'cache')
            inputs=ObservationPlanInputs(*case_input(CASES[1]));bundle=ObservationBundle(root/'data',Config);plan=bundle.create(inputs);publish_fixture(bundle,inputs,plan)
            before={str(p.relative_to(bundle.path)):file_hash(p) for p in bundle.path.rglob('*') if p.is_file()}
            level=next(p.obligation.data for p in plan.obligations if p.obligation.id=='output-levels')
            spectrum=next(p.obligation.data for p in plan.obligations if p.obligation.id=='output-spectrum')
            with bundle.open() as reader:
                result=reader.analyse(level);self.assertFalse(result.cache_hit);self.assertFalse(result.values.flags.writeable)
                n=4096;x=np.sin(np.arange(n)*.07)
                for i,row in enumerate(result.values):
                    a=x[i*256:(i+1)*256];self.assertEqual(row[0],len(a));self.assertAlmostEqual(row[-1],float(np.mean(a*a)),places=13)
                self.assertTrue(reader.analyse(level).cache_hit)
                power=reader.analyse(spectrum);w=.5-.5*np.cos(2*np.pi*np.arange(n)/n)
                self.assertAlmostEqual(float(power.values[:,0].sum()),float(np.sum(x*x*w*w)/np.sum(w*w)),places=12)
                stereo=level.inputs[0];corr=MetricRequirement(MetricKind.CORRELATION,(stereo,),256)
                correlations=reader.analyse(corr).correlations();self.assertTrue(all(abs(r-1)<1e-12 for r in correlations))
            with bundle.open() as reader,patch('numpy.fft.rfft',side_effect=AssertionError('cache not reused')):
                self.assertTrue(reader.analyse(spectrum).cache_hit)
                self.assertGreater(reader.service.analysis.clean_cache(),0)
            self.assertEqual(before,{str(p.relative_to(bundle.path)):file_hash(p) for p in bundle.path.rglob('*') if p.is_file()})
            with self.assertRaises(ValueError):reader.analyse(level)
    def test_zero_variance_and_whole_bins_retain_exact_boundaries(self):
        # Numeric helper validates centered stats and explicit undefined results.
        from submediant.observation_analysis import ObservationMetricResult
        from submediant.observation_planning import ObservationDerivations
        source=StageIdentity('s',ObservationStageKind.SOURCE,identity('s'))
        sample=SampleRequirement(ObservationSubject(source,('s',),'out'),ObservationWindow(0,256,24000,('FL','FR')))
        need=MetricRequirement(MetricKind.CORRELATION,(sample,),128)
        stats=np.array([[128,1,1,0,0,0],[128,0,0,2,2,-2]],dtype=np.float64)
        validate_metric(need,stats)
        self.assertIsNone(ObservationMetricResult('key',need,stats,False).correlations()[0])
        self.assertAlmostEqual(ObservationMetricResult('key',need,stats,False).correlations()[1],-1.0)
        with self.assertRaisesRegex(ValueError,'counts'):validate_metric(need,stats+1)
    def test_corrupt_cache_and_aliases_fail_without_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            class Config(ObservationBundleConfig):
                def get_analysis_options(self):return ObservationAnalysisOptions(root/'cache')
            bundle=ObservationBundle(root/'data',Config);inputs=ObservationPlanInputs(*case_input(CASES[1]));plan=bundle.create(inputs);publish_fixture(bundle,inputs,plan)
            need=next(p.obligation.data for p in plan.obligations if p.obligation.id=='output-levels')
            with bundle.open() as reader:key=reader.analyse(need).key
            (root/'cache'/key/'data.npy').write_bytes(b'bad')
            with bundle.open() as reader,self.assertRaises(ValueError):reader.analyse(need)
            class Aliased(ObservationBundleConfig):
                def get_analysis_options(self):return ObservationAnalysisOptions(root/'data'/'cache')
            with ObservationBundle(bundle.path,Aliased).open() as reader,self.assertRaisesRegex(ValueError,'overlaps'):reader.analyse(need)

    def test_impossible_sufficient_statistics_are_rejected(self):
        source=StageIdentity('s',ObservationStageKind.SOURCE,identity('s'))
        sample=SampleRequirement(ObservationSubject(source,('s',),'out'),ObservationWindow(0,1,24000,('mono',)))
        need=MetricRequirement(MetricKind.LEVELS,(sample,),1)
        for values in ([[1,1,1,0]],[[1,-1,-1,0]],[[1,-1,1,1]]):
            with self.subTest(values=values),self.assertRaises(ValueError):validate_metric(need,np.array(values,dtype=np.float64))

        stereo=replace(sample,window=replace(sample.window,channels=('FL','FR')))
        with self.assertRaisesRegex(ValueError,'Singleton'):validate_metric(MetricRequirement(MetricKind.CORRELATION,(stereo,),1),np.array([[1,1,1,1,1,1]],dtype=np.float64))

    def test_hann_dc_and_nyquist_normalization_and_stable_paired_stats(self):
        from submediant.observation_analysis import ObservationAnalysis
        from submediant.observation_planning import ObservationPlanningOptions,ObservationDerivations,DerivationRule
        source=StageIdentity('s',ObservationStageKind.SOURCE,identity('s'));subject=ObservationSubject(source,('s',),'out')
        sample=SampleRequirement(subject,ObservationWindow(0,256,24000,('FL','FR')))
        offer=AcquisitionSpec('samples',sample,ObservationTimeline(24000))
        class Reader:
            def read(self,id,start,stop):return self.values[start:stop]
        reader=Reader();analysis=ObservationAnalysis(ObservationAnalysisOptions(),ObservationPlanningOptions(),ObservationDerivations())
        # DC + Nyquist energy has a known mean-square after periodic Hann.
        reader.values=np.column_stack((np.ones(256),(-1.)**np.arange(256)))
        spectrum=MetricRequirement(MetricKind.SPECTRUM,(sample,),256)
        values=analysis._compute(reader,spectrum,(offer,),DerivationRule.SAMPLE_SPECTRUM)
        np.testing.assert_allclose(values.sum(axis=0),[1,1],rtol=1e-13)
        # A large DC offset must not destroy the covariance's small variation.
        x=np.arange(256,dtype=np.float64);reader.values=np.column_stack((1e9+x,1e9-x))
        corr=MetricRequirement(MetricKind.CORRELATION,(sample,),128)
        stats=analysis._compute(reader,corr,(offer,),DerivationRule.SAMPLE_CORRELATION)
        from submediant.observation_analysis import ObservationMetricResult,_corr_merge
        merged=_corr_merge(stats[0],stats[1]);result=ObservationMetricResult('test',corr,np.array([merged]),False)
        self.assertAlmostEqual(result.correlations()[0],-1,places=13)

    def test_whole_bin_levels_match_original_samples_for_exact_subwindow(self):
        from submediant.observation_analysis import ObservationAnalysis
        from submediant.observation_planning import ObservationPlanningOptions,ObservationDerivations,DerivationRule
        stage=StageIdentity('s',ObservationStageKind.SOURCE,identity('s'))
        sample=SampleRequirement(ObservationSubject(stage,('s',),'out'),ObservationWindow(0,256,24000,('mono',)))
        raw=np.sin(np.arange(256)*.13);rows=[]
        for start in range(0,256,64):
            x=raw[start:start+64];rows.append([len(x),x.min(),x.max(),np.mean(x*x)])
        metric=MetricRequirement(MetricKind.LEVELS,(sample,),64);offer=AcquisitionSpec('bins',metric,ObservationTimeline(24000))
        need=MetricRequirement(MetricKind.LEVELS,(replace(sample,window=replace(sample.window,start=64,stop=192)),),128)
        class Reader:
            def read(self,id,start,stop):return np.array(rows)[start:stop]
        analysis=ObservationAnalysis(ObservationAnalysisOptions(),ObservationPlanningOptions(),ObservationDerivations())
        result=analysis._compute(Reader(),need,(offer,),DerivationRule.WHOLE_BINS);x=raw[64:192]
        np.testing.assert_allclose(result,[[128,x.min(),x.max(),np.mean(x*x)]],rtol=1e-14)
