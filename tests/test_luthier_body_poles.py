import unittest
import numpy as np
from scripts.luthier_body_pole_study import scaled_bank
from submediant.luthier_fixed_boundary import EnrichedModalBank
from submediant.luthier_spatial_body import SpatialOptions
from submediant.luthier_discretization import DiscretizationAnalyzer

class BodyPoleTests(unittest.TestCase):
    def test_poles_preserve_damping_ratios_and_modal_coupling(self):
        w=(2*np.pi*np.array([200.,600.,2400.]))**2;c=.2*np.sqrt(w);force=np.array([1.,-.4,.2]);obs=np.ones((1,3))
        b=EnrichedModalBank(DiscretizationAnalyzer.coefficients(w,c,force,24000),obs,np.zeros((1,3)),obs.sum(axis=0),w,c,force,SpatialOptions(),'0'*64)
        self.assertIs(scaled_bank(b,1.),b)
        for scale in (.85,.7):
            q=scaled_bank(b,scale)
            np.testing.assert_allclose(np.sqrt(q.squared_frequency/w),scale)
            np.testing.assert_allclose(q.damping/np.sqrt(q.squared_frequency),c/np.sqrt(w))
            for field in ('force','observations','positions','compact'):np.testing.assert_array_equal(getattr(q,field),getattr(b,field))
            self.assertTrue(all(max(abs(np.roots(row[3:])))<1 for row in q.filters))
        with self.assertRaises(ValueError):scaled_bank(b,.5)

if __name__=='__main__':unittest.main()
