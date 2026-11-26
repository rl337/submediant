import unittest
import numpy as np
from pyiv import get_injector
from submediant.spectral_energy import BandAnalysisOptions,BandEnergyAnalyzer
from submediant.reference_energy_bands import ReferenceBandConfig,ReferenceBandAnalyzer
from submediant.luthier_error_landscape import LandscapeOptions,LandscapeSpectra


class LandscapeTests(unittest.TestCase):
    def test_coherent_cache_matches_direct_percentile_analyzer(self):
        energy=BandEnergyAnalyzer(BandAnalysisOptions());service=LandscapeSpectra(LandscapeOptions(),energy)
        bands=get_injector(ReferenceBandConfig()).inject(ReferenceBandAnalyzer)
        t=np.arange(4321)/24000
        reference=.1*np.sin(2*np.pi*440*t)+.03*np.cos(2*np.pi*980*t)
        basis=np.array([reference,.1*np.sin(2*np.pi*440*t),.02*np.sin(2*np.pi*9000*t)])
        ref=energy.analyze_samples(reference,sample_rate=24000);schema=bands.fit(ref)
        coefficients=np.array([[1,0,0],[.5,.2,1],[1,-1,0],[0,0,0],[1,0,2]])
        gram=service.prepare(basis);cached=service.scores(gram,coefficients,ref.mean_power_spectrum,schema.weights())
        for i,c in enumerate(coefficients):
            direct=energy.analyze_samples(c@basis,sample_rate=24000)
            np.testing.assert_allclose(service.power(gram,c[None,:])[0],direct.mean_power_spectrum,atol=1e-15,rtol=1e-8)
            report=bands.compare_analyses(ref,direct,schema)
            expected=np.array([b['squaredDiscrepancy']/report['reference']['totalPower'] for b in report['bands']])
            np.testing.assert_allclose(cached['bands'][i],expected,atol=1e-13,rtol=1e-8)
            self.assertAlmostEqual(cached['loss'][i],sum(expected),places=12)
        self.assertAlmostEqual(cached['loss'][3],1.)
        self.assertGreater(cached['excess'][4].sum(),0)

    def test_cancellation_and_batch_partition(self):
        energy=BandEnergyAnalyzer(BandAnalysisOptions());service=LandscapeSpectra(LandscapeOptions(),energy)
        x=np.random.default_rng(6).normal(0,.02,6000);gram=service.prepare(np.array([x,x]))
        c=np.array([[1,-1],[1,-.999],[.2,.3]])
        whole=service.power(gram,c)
        np.testing.assert_allclose(whole,np.concatenate([service.power(gram,r[None,:]) for r in c]),atol=1e-18)
        self.assertLess(whole[0].max(),1e-18)
        with self.assertRaises(ValueError):service.prepare(np.zeros((9,100)))
        with self.assertRaises(ValueError):service.scores(gram,c,np.zeros(1025),np.ones((1,1025)))

    def test_structural_deduplication_and_fixed_direct_formula(self):
        from scripts.luthier_landscape_study import inventory,AXES,structural_key,basis_for,coefficients
        candidates,cells=inventory(AXES)
        self.assertEqual(len(cells),11760)
        self.assertLess(len(candidates),len(cells))
        by_id={c['id']:c for c in candidates}
        for cell in cells:self.assertEqual(structural_key(cell),structural_key(by_id[cell['candidate']]))
        rng=np.random.default_rng(3);direct=rng.normal(0,.01,8000);legacy=rng.normal(0,.01,8000)
        stems=dict(base=direct+legacy,direct=direct,legacy=legacy,top=direct*.1,back=direct*.1,aperture=direct*.1)
        c=dict(method='aligned-fir',cutoff=700.,scope='whole-body',legacy=0.,physical=0.,back=2.,aperture=2.)
        actual=np.array(coefficients(c))@basis_for(stems,(c['method'],c['cutoff'],c['scope']))
        np.testing.assert_allclose(actual,direct,atol=1e-17)


if __name__=='__main__':unittest.main()
