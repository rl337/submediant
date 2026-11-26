import unittest
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.luthier_discretization import DiscretizationConfig,DiscretizationAnalyzer

class DiscretizationTests(unittest.TestCase):
    def test_known_analog_oracle_and_zero_residue(self):
        a=get_injector(DiscretizationConfig()).inject(DiscretizationAnalyzer)
        w=(2*np.pi*np.array([200.,1200.,3600.]))**2;c=np.array([20.,300.,1000.]);r=np.array([.2,0.,-.4])
        filters=a.coefficients(w,c,r,24000);recovered=a.recover(filters)
        for actual,expected in zip(recovered,(w,c,r)):np.testing.assert_allclose(actual,expected,rtol=1e-10,atol=1e-10)
        hz=np.linspace(100,4000,1000);omega=2*np.pi*hz;reference=r[-1]*(-omega**2)/(w[-1]-omega**2+1j*c[-1]*omega);errors=[]
        for rate in a.options.rates:
            row=a.coefficients(w,c,r,rate)[-1];response=signal.freqz(row[:3],row[3:],worN=hz,fs=rate)[1]
            errors.append(np.linalg.norm(response-reference))
        self.assertTrue(all(x>y for x,y in zip(errors,errors[1:])))

    def test_rejects_unsupported_or_ill_conditioned_filters(self):
        a=get_injector(DiscretizationConfig()).inject(DiscretizationAnalyzer)
        for row in ([1,0,0,1,-1,.2],[1,-2,1,1,-2+1e-14,1-1e-15],[1,-2,1,1,float('nan'),.2]):
            with self.subTest(row=row),self.assertRaises(ValueError):a.recover(np.array([row]))

if __name__=='__main__':unittest.main()
