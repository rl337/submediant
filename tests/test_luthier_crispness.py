import unittest
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.luthier_crispness import CrispnessConfig,CrispnessAnalyzer


class CrispnessTests(unittest.TestCase):
    def test_shelf_gains_stability_null_and_initialization(self):
        c=get_injector(CrispnessConfig()).inject(CrispnessAnalyzer);constant=np.full((4,24000),.2)
        for corner in (1500.,2500.,4000.):
            for boost in (0.,3.,6.,12.):
                b,a=c.shelf_coefficients(corner,boost);self.assertLess(max(abs(np.roots(a))),1)
                gain=abs(signal.freqz(b,a,worN=[0,np.pi])[1]);np.testing.assert_allclose(gain,[1.,10**(boost/20)],rtol=1e-12)
                np.testing.assert_allclose(c.shelf(constant,corner,boost),constant,atol=1e-14)
                if boost==0:np.testing.assert_array_equal(c.shelf(constant,corner,boost),constant)
        impulse=np.zeros((4,24000));impulse[:,500]=1
        y=c.shelf(impulse,2500,9);np.testing.assert_array_equal(y[:,:500],0)
        self.assertGreater(np.max(abs(c.shelf(constant,2500,9,False)-constant)),.1)
        for corner,boost in ((0,0),(2500,13),(np.nan,3)):
            with self.assertRaises(ValueError):c.shelf(constant,corner,boost)

    def test_attack_support_energy_and_windowwise_objective(self):
        c=get_injector(CrispnessConfig()).inject(CrispnessAnalyzer);t=np.arange(24000)/24000;x=.1*np.sin(2*np.pi*500*t);waves=np.tile(x,(4,1))
        for duration in (20,40,80,120):
            np.testing.assert_array_equal(c.attack(waves,duration,0),waves)
            raw=c.attack(waves,duration,2);np.testing.assert_array_equal(raw[:,int(duration*24):],waves[:,int(duration*24):])
            y,g=c.normalize(raw,waves);self.assertAlmostEqual(float(np.sum(y*y)/np.sum(waves*waves)),1.,places=12)
        self.assertEqual(c.measure(x,waves)['loss'],0)
        stereo=np.column_stack((x,-x));np.testing.assert_array_equal(c.attack_powers(stereo),c.attack_powers(x))
        ref=x.copy();pred=x.copy();ref[:1408]=.1*np.sin(2*np.pi*500*t[:1408]);ref[1408:2816]=.1*np.sin(2*np.pi*4000*t[1408:2816])
        pred[:1408]=.1*np.sin(2*np.pi*4000*t[:1408]);pred[1408:2816]=.1*np.sin(2*np.pi*500*t[1408:2816])
        result=c.measure(ref,np.tile(pred,(4,1)));self.assertGreater(result['attackLoss'],.3);self.assertAlmostEqual(sum(result['referenceAttackWindowWeights']),1)
        for value in (np.zeros((4,24000)),np.full((4,24000),np.nan)):
            with self.assertRaises(ValueError):c.normalize(value,waves)

if __name__=='__main__':unittest.main()
