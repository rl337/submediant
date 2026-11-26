import unittest
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.luthier_discretization import DiscretizationAnalyzer, DiscretizationOptions
from submediant.luthier_oversampled_body import OversampledBodyConfig, OversampledBodyRenderer, OversampledBodyOptions
from submediant.luthier_spatial_body import SpatialBody, SpatialOptions


class OversampledBodyTests(unittest.TestCase):
    def body(self):
        a=DiscretizationAnalyzer(DiscretizationOptions())
        filters=a.coefficients((2*np.pi*np.array([210.,1200.,3500.]))**2,np.array([80.,200.,500.]),np.array([.2,-.3,.1]),24000)
        observations=np.array([[1.,.2,.3],[.1,.7,-.2]])
        return SpatialBody(filters,observations,np.array([[0.,0.,.015],[0.,0.,-.015]]),observations.sum(axis=0),SpatialOptions())

    def service(self,factor):
        class Config(OversampledBodyConfig):
            def get_oversampled_body_options(self):return OversampledBodyOptions(factor=factor)
        return get_injector(Config()).inject(OversampledBodyRenderer)

    def test_latency_image_sum_block_partition_and_tail(self):
        body=self.body();drive=np.zeros(4096);drive[512]=1
        frequencies=np.array([0.,210.,777.,1600.,3500.,9000.,11900.])
        for factor in (1,2,4,8):
            for receiver in (None,[0.,0.,1.]):
                with self.subTest(factor=factor,receiver=receiver):
                    service=self.service(factor)
                    a=service.render(body,drive,receiver,257,True)
                    b=service.render(body,drive,receiver,8192,True)
                    np.testing.assert_array_equal(a,b)
                    measured=np.exp(-2j*np.pi*frequencies[:,None]*(np.arange(len(a))-512)/24000)@a
                    np.testing.assert_allclose(measured,service.transfer(body,frequencies,receiver),rtol=2e-7,atol=2e-9)
                    self.assertLess(np.max(abs(a[-256:])),1e-12)
                    self.assertEqual(len(service.render(body,drive,receiver)),len(drive))
                    if factor==1:np.testing.assert_allclose(a[:len(drive)],body.direct_render(drive,receiver),rtol=1e-9,atol=1e-12)

    def test_resampling_gain_stopband_and_invalid_inputs(self):
        for factor in (2,4,8):
            service=self.service(factor);fir=service.resampler()
            self.assertAlmostEqual(float(fir.sum()),1.,places=14)
            passband=signal.freqz(fir,[1.],worN=np.linspace(0,2*np.pi*3600/(24000*factor),100))[1]
            stopband=signal.freqz(fir,[1.],worN=np.linspace(2*np.pi*14000/(24000*factor),np.pi,1000))[1]
            self.assertLess(np.max(abs(abs(passband)-1)),1e-6)
            self.assertLess(np.max(abs(stopband)),1e-6)
        service=self.service(8)
        for bad in ([],[np.nan],[[1.]]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):service.render(self.body(),bad)

if __name__=='__main__':unittest.main()
