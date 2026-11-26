"""Frozen reference quantiles, spectrum conservation and candidate independence."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceBandOptions,ReferenceBandConfig,ReferenceBandSchema
from submediant.spectral_energy import BandEnergyAnalyzer,BandAnalysisOptions,SpectralEnergyAnalysis

class ReferenceBandTests(unittest.TestCase):
    def setUp(self):
        self.a=get_injector(ReferenceBandConfig()).inject(ReferenceBandAnalyzer)
        self.t=np.arange(12000)/24000
    def analysis(self,p):
        o=BandAnalysisOptions();return SpectralEnergyAnalysis(o,'a'*64,'synthetic',0,240,1,np.ones((1,11)),np.asarray(p,dtype=float))
    def test_flat_spectrum_quantiles_and_complete_partition(self):
        r=self.analysis(np.ones(1025));schema=self.a.fit(r)
        self.assertEqual(schema.effective_bands,11)
        weights=schema.weights()
        np.testing.assert_array_equal(weights.sum(axis=0),np.ones(1025))
        shares=weights@r.mean_power_spectrum/r.mean_power_spectrum.sum()
        np.testing.assert_allclose(shares,np.full(11,1/11),atol=1/1025)
        self.assertEqual(schema,ReferenceBandSchema.parse(schema.to_json()))
    def test_concentrated_spectrum_merges_unresolved_boundaries(self):
        p=np.zeros(1025);p[50]=1;schema=self.a.fit(self.analysis(p))
        self.assertLess(schema.effective_bands,11)
        self.assertTrue(all(b-a>=2 for a,b in zip(schema.bin_edges[:-1],schema.bin_edges[1:])))
        np.testing.assert_array_equal(schema.weights().sum(0),np.ones(1025))
    def test_reference_only_gain_invariance_and_added_high_energy(self):
        x=.1*np.sin(2*np.pi*440*self.t)+.03*np.sin(2*np.pi*1800*self.t)
        band=get_injector(ReferenceBandConfig()).inject(BandEnergyAnalyzer)
        ref=band.analyze_samples(x,sample_rate=24000);schema=self.a.fit(ref)
        quiet=band.analyze_samples(x*.1,sample_rate=24000)
        self.assertEqual(schema.bin_edges,self.a.fit(quiet).bin_edges)
        y=x+.08*np.sin(2*np.pi*9000*self.t)
        result=self.a.compare_samples(x,y,sample_rate=24000,schema=schema)
        self.assertEqual(result['schema']['binEdges'],list(schema.bin_edges))
        self.assertGreater(result['predicted']['shares'][-1],result['reference']['shares'][-1])
        self.assertGreater(result['predictedToReferencePower'],1)
        self.assertAlmostEqual(sum(result['predicted']['shares']),1)
    def test_equal_shares_do_not_hide_within_band_mismatch(self):
        p=np.ones(1025);r=self.analysis(p);schema=self.a.fit(r);q=p.copy()
        lo,hi=schema.bin_edges[:2];q[lo:hi]=0;q[lo]=(hi-lo)
        result=self.a.compare_analyses(r,self.analysis(q),schema)
        np.testing.assert_allclose(result['reference']['shares'],result['predicted']['shares'])
        self.assertGreater(result['bands'][0]['staticMagnitudeErrorPercent'],50)
    def test_silence_and_config_substitution(self):
        result=self.a.compare_samples(np.zeros(4096),np.zeros(4096),sample_rate=24000)
        self.assertEqual(result['status'],'unavailable')
        class Marker(ReferenceBandAnalyzer):pass
        class Custom(ReferenceBandConfig):
            def get_reference_band_analyzer_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(ReferenceBandAnalyzer),Marker)

    def test_frozen_schema_snippets_silent_candidate_and_protocol_rejection(self):
        from submediant.reference_energy_bands import ReferenceSpectrum,canonical
        r=self.analysis(np.ones(1025));schema=self.a.fit(r)
        silent=self.a.compare_analyses(r,self.analysis(np.zeros(1025)),schema)
        self.assertIsNone(silent['predicted']['shares'])
        self.assertAlmostEqual(silent['bands'][0]['staticMagnitudeErrorPercent'],100)
        shifted=self.analysis(np.arange(1025,dtype=float))
        result=self.a.compare_analyses(shifted,r,schema)
        self.assertEqual(result['schemaId'],schema.identity)
        self.assertNotEqual(result['reference']['shares'],np.diff(schema.achieved_quantiles).tolist())
        observation=ReferenceSpectrum.from_analysis(r)
        other=replace(observation,protocol_json=canonical({'different':'protocol'}))
        with self.assertRaises(ValueError):self.a.compare_spectra(other,other,schema)
        with self.assertRaises(ValueError):self.a.fit(self.analysis(np.zeros(1025)))
        damaged=schema.to_json();damaged['binEdges'][0]=1
        with self.assertRaises(ValueError):ReferenceBandSchema.parse(damaged)

    def test_framewise_missing_excess_and_removal_conserve_full_domain(self):
        from submediant.reference_energy_bands import framewise_band_report,removal_curve
        schema=self.a.fit(self.analysis(np.ones(1025)))
        r=np.ones((1025,3),dtype=complex);m=r.copy();m[:200]*=.5;m[800:]*=2
        result=framewise_band_report(r,m,schema,protocol_json=schema.protocol_json)
        rows=result['bands'];total=result['unfiltered']
        self.assertAlmostEqual(sum(v['referenceShare'] for v in rows),1)
        self.assertAlmostEqual(sum(v['squaredErrorOverFullReference'] for v in rows),total['squaredErrorOverFullReference'])
        self.assertAlmostEqual(total['missingOverFullReference']+total['excessOverFullReference'],total['squaredErrorOverFullReference'])
        self.assertGreater(rows[-1]['excessOverFullReference'],0)
        order=list(range(schema.effective_bands));curve=removal_curve(result,order)
        for i in range(len(rows)):
            self.assertAlmostEqual(curve[i]['referenceRetained']-curve[i+1]['referenceRetained'],rows[i]['referenceShare'])
        self.assertEqual(curve[-1]['referenceRetained'],0)
        self.assertEqual(curve[-1]['errorRetained'],0)
        with self.assertRaises(ValueError):framewise_band_report(r,m,schema,protocol_json='{}')

    def test_temporal_mismatch_not_hidden_by_equal_static_powers(self):
        from submediant.reference_energy_bands import framewise_band_report
        schema=self.a.fit(self.analysis(np.ones(1025)))
        r=np.ones((1025,2),dtype=complex);r[:,1]=0;m=r[:,::-1]
        report=framewise_band_report(r,m,schema,protocol_json=schema.protocol_json)
        self.assertGreater(report['unfiltered']['normalizedErrorPercent'],100)
        self.assertAlmostEqual(report['predictedToReferencePower'],1)

    def test_shared_timbre_comparisons_use_injected_frozen_bands(self):
        from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer
        class Marker(ReferenceBandAnalyzer):
            def compare_samples(self,*args,**kwargs):
                result=super().compare_samples(*args,**kwargs);result['injectedMarker']=True;return result
        class Custom(TimbreAnalysisConfig):
            def get_reference_band_analyzer_class(self):return Marker
        inj=get_injector(Custom());a=inj.inject(InstrumentTimbreAnalyzer)
        x=.1*np.sin(2*np.pi*440*self.t)
        schema=inj.inject(ReferenceBandAnalyzer).fit(inj.inject(BandEnergyAnalyzer).analyze_samples(x,sample_rate=24000))
        for result in (a.compare(x,x,sample_rate=24000,reference_band_schema=schema),a.compare_steady(x,x,sample_rate=24000,fundamental_hz=440,reference_band_schema=schema)):
            self.assertTrue(result['staticEnergy']['injectedMarker'])
            self.assertEqual(result['staticEnergy']['schemaId'],schema.identity)

    def test_framewise_phase_invariance_and_zero_reference_tail_penalty(self):
        from submediant.reference_energy_bands import framewise_band_report
        p=np.zeros(1025);p[50]=1;schema=self.a.fit(self.analysis(p))
        r=np.zeros((1025,3),dtype=complex);r[50]=1
        same=framewise_band_report(r,-r,schema,protocol_json=schema.protocol_json)
        self.assertEqual(same['unfiltered']['squaredErrorOverFullReference'],0)
        m=r.copy();m[-1]=1
        result=framewise_band_report(r,m,schema,protocol_json=schema.protocol_json)
        tail=result['bands'][-1]
        self.assertIsNone(tail['normalizedErrorPercent'])
        self.assertGreater(tail['excessOverFullReference'],0)
        self.assertGreater(result['unfiltered']['normalizedErrorPercent'],0)
