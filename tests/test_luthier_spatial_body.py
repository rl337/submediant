import unittest
import numpy as np
from submediant.luthier_spatial_body import SpatialOptions,SpatialBodyCompiler
from submediant.luthier_body_assembly import RadiationSnapshot,RadiationCompiler,combine_radiation
from submediant.luthier_fholes import CutPlateOptions
from submediant.luthier_cut_body import CutBodyOptions


class SpatialTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=RadiationSnapshot(CutPlateOptions(),CutBodyOptions(),.047,tuple(map(tuple,np.diag([1e6,4e6,9e6]))),((.3,.002,.5),(.1,.004,-.1),(.2,-.001,.2)))
        ports=np.tile(np.array(self.snapshot.ports)[:,1]/4,(4,1))
        xy=np.array([[-.05,-.03],[-.05,.03],[.05,-.03],[.05,.03]])
        self.body=SpatialBodyCompiler(SpatialOptions()).compile(self.snapshot,ports,xy,2)

    def test_compact_sum_and_time_frequency_agreement(self):
        hz=np.geomspace(10,10000,100)
        expected=combine_radiation(RadiationCompiler().compile(self.snapshot))
        np.testing.assert_allclose(self.body.transfer(hz),expected.transfer(hz),atol=1e-10)
        x=np.random.default_rng(7).normal(0,.001,6000);x[-1000:]=0
        receivers=[None,np.array([0.,0.,1.]),np.array([0.,1.,0.])]
        for y,r in zip(self.body.render_many(x,receivers),receivers):
            np.testing.assert_allclose(y,self.body.direct_render(x,r),atol=1e-10,rtol=1e-8)

    def test_propagation_frame_invariance(self):
        hz=np.geomspace(30,900,50);r=np.array([.3,.4,np.sqrt(.75)])
        shift=np.array([.2,-.4,.8])
        np.testing.assert_allclose(self.body.transfer(hz,r),self.body.transfer(hz,r+shift,self.body.positions+shift),atol=1e-12)
        rotation=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        np.testing.assert_allclose(self.body.transfer(hz,r),self.body.transfer(hz,rotation@r,self.body.positions@rotation.T),atol=1e-12)
        # Co-located point volumes recover compact propagation exactly at1m.
        np.testing.assert_allclose(self.body.transfer(hz),self.body.transfer(hz,[0,0,1],np.zeros_like(self.body.positions)),atol=1e-12)


if __name__=='__main__':unittest.main()
