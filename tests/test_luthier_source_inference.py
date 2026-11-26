import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_source_inference import BodyInferenceConfig,BodyInferenceAnalyzer,BodyInferenceRenderer
from submediant.luthier_spatial_body import SpatialBody,SpatialOptions


class SourceInferenceTests(unittest.TestCase):
    def test_reference_masks_and_gain_invariance(self):
        analyzer=get_injector(BodyInferenceConfig()).inject(BodyInferenceAnalyzer)
        hz=np.fft.rfftfreq(8192,1/24000);p=np.exp(-((hz-220)/3)**2)+.3*np.exp(-((hz-440)/3)**2)
        report,masks=analyzer.reference_pair([p,p*7],[220.,220.],[(219.,221.),(219.,221.)])
        self.assertTrue(report['eligible']);self.assertAlmostEqual(report['referenceLoss'],0)
        domain=(hz>=30)&(hz<=900)
        for mask in masks:np.testing.assert_array_equal(mask.sum(axis=0),domain)
        v,_=analyzer.vector(p,masks[0]);q=p.copy();q[hz>400]*=.01;w,_=analyzer.vector(q,masks[0])
        self.assertGreater(analyzer.loss(v,w),.03);self.assertEqual(analyzer.loss(v,None),1.)
        with self.assertRaises(ValueError):analyzer.reference_pair([p*0,p],[220.,220.],[(220.,220.)]*2)
        high=np.exp(-((hz-660)/3)**2)
        report,_=analyzer.reference_pair([high,high],[660.,660.],[(659.,661.)]*2)
        self.assertFalse(report['eligible'])

    def test_cached_renderer_matches_causal_convolution(self):
        renderer=get_injector(BodyInferenceConfig()).inject(BodyInferenceRenderer)
        body=SpatialBody(np.array([[.01,0,0,1,-1.8,.81]]*3),np.array([[.2,.1,-.1],[.4,-.2,.3]]),np.array([[.1,0,.015],[-.1,0,-.015]]),np.array([.6,-.1,.2]),SpatialOptions())
        receivers=[[0,0,1],[0,0,-1],[0,1,0],[1/np.sqrt(3)]*3];x=np.random.default_rng(9).normal(0,.01,24000)
        actual=renderer.render(x,renderer.kernel(body,receivers))
        for row,r in zip(actual,receivers):np.testing.assert_allclose(row,body.direct_render(x,r),atol=1e-12,rtol=1e-10)


if __name__=='__main__':unittest.main()
