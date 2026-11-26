import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_violin_candidate import ViolinCandidateConfig,ViolinFitAnalyzer,ViolinKernelRenderer
from submediant.luthier_fixed_boundary import EnrichedModalBank
from submediant.luthier_spatial_body import SpatialOptions
from submediant.luthier_discretization import DiscretizationAnalyzer


class ViolinCandidateTests(unittest.TestCase):
    def test_channel_power_masks_weighting_and_reference_percentiles(self):
        a=get_injector(ViolinCandidateConfig()).inject(ViolinFitAnalyzer)
        t=np.arange(24000)/24000;x=np.sin(2*np.pi*300*t)
        p=a.power(x);np.testing.assert_array_equal(p,a.power(np.column_stack((x,-x))))
        for anchors,ranges in (([300.,302.],[[298.,303.],[300.,304.]]),([780.,782.],[[777.,783.],[779.,785.]])):
            evidence,masks=a.masks(anchors,ranges);self.assertGreaterEqual(len(evidence['harmonics']),2)
            domain=(np.fft.rfftfreq(8192,1/24000)>=30)&(np.fft.rfftfreq(8192,1/24000)<=3600)
            for m in masks:np.testing.assert_array_equal(m.sum(axis=0),domain)
        self.assertAlmostEqual(a.score([0.,1.,1.],[{'pitch':60},{'pitch':60},{'pitch':62}]),.75)
        self.assertEqual(a.loss(p/p.sum(),None),1)
        report=a.report(p,p,'identity');self.assertEqual(report['magnitudePercent'],0.)
        q=p+a.power(np.sin(2*np.pi*9000*t))
        report=a.report(p,q,'model-only high energy');self.assertGreater(report['excessPercent'],50)
        schema=report['percentiles']['schema'];self.assertEqual(schema['frequencyEdgesHz'][0],0);self.assertEqual(schema['frequencyEdgesHz'][-1],12000)
        np.testing.assert_array_equal(a.grid(),a.grid());self.assertEqual(a.grid().shape,(64,2));self.assertEqual(a.local([0,.01]).shape,(16,2))
        for invalid in (np.zeros(23999),np.zeros((24000,3)),np.full(24000,np.nan)):
            with self.assertRaises(ValueError):a.power(invalid)

    def test_measured_cache_handles_boundaries_broadband_and_negative_lags(self):
        renderer=get_injector(ViolinCandidateConfig()).inject(ViolinKernelRenderer)
        w=(2*np.pi*np.array([200.,800.,1600.]))**2;c=np.array([25.,60.,150.]);force=np.array([.8,.4,-.2])
        obs=np.array([[.2,.4,.1],[-.1,.2,.3],[.3,.1,-.1]])
        positions=np.array([[0.,0.,.015],[.1,0.,-.015],[-.1,0.,.015]])
        bank=EnrichedModalBank(DiscretizationAnalyzer.coefficients(w,c,force,24000),obs,positions,obs.sum(axis=0),w,c,force,SpatialOptions(),'0'*64)
        receivers=np.array([[0.,0.,1.],[1.,0.,0.]])
        kernels=renderer.measure(bank,receivers);self.assertGreater(np.max(abs(kernels[:,:1024])),0)
        x=np.zeros(24000);x[[0,12000,23999]]=[1.,-.4,.7]
        errors=renderer.check(bank,kernels,receivers,[x,np.random.default_rng(42).normal(size=24000)*.1])
        self.assertLess(max(errors),1e-8)

if __name__=='__main__':unittest.main()
