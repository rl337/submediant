import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_harmonic_combo import HarmonicComboConfig,HarmonicCombo

class HarmonicComboTests(unittest.TestCase):
    def test_reconstruction_factorial_and_determinism(self):
        c=get_injector(HarmonicComboConfig()).inject(HarmonicCombo)
        t=np.arange(24000)/24000;phase=2*np.pi*220*t
        x=np.sin(phase)+.1*np.sin(6*phase);base=np.array([x,x*.5,-x,x*.2]);ref=(np.sin(phase)+(.5+.2*np.sin(2*np.pi*5*t))*np.sin(6*phase))[:,None]
        state=c.prepare(ref,base,np.full(24000,220.))
        np.testing.assert_allclose(c.inverse(state['z']),base,atol=2e-15)
        np.testing.assert_allclose(c.inverse(state['z']*2),base*2,atol=4e-15)
        np.testing.assert_array_equal(c.transform(state,base,'both',0.)[0],base)
        for kind in ('static','motion','both','reversed'):
            for strength in (.5,1.):
                with self.subTest(kind=kind,strength=strength):
                    y,m=c.transform(state,base,kind,strength)
                    np.testing.assert_array_equal(y,c.transform(state,base,kind,strength)[0])
                    np.testing.assert_allclose(np.sum(y*y),np.sum(base*base),rtol=1e-13)
                    np.testing.assert_allclose(y[1],y[0]*.5,atol=1e-14);np.testing.assert_allclose(y[2],-y[0],atol=1e-14)
                    np.testing.assert_allclose(m['estimatedMotionPowerRatio'],1.,atol=1e-12)
                    self.assertTrue(np.isfinite(y).all())
        with self.assertRaises(ValueError):c.prepare(ref,base*0,np.full(24000,220.))
        state['reliable'][:]=False
        y,_=c.transform(state,base,'motion',1.)
        np.testing.assert_allclose(y,base,atol=2e-15)

if __name__=='__main__':unittest.main()
