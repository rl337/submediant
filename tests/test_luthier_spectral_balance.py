import unittest
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.luthier_spectral_balance import SpectralBalanceConfig,SpectralBalanceAnalyzer


class SpectralBalanceTests(unittest.TestCase):
    def test_fit_and_realized_filter_move_energy_without_target_level_matching(self):
        s=get_injector(SpectralBalanceConfig()).inject(SpectralBalanceAnalyzer);t=np.arange(24000)/24000
        x=np.sin(2*np.pi*400*t)+.2*np.sin(2*np.pi*1800*t);r=.2*np.sin(2*np.pi*400*t)+np.sin(2*np.pi*1800*t)
        p=s.analysis.power(x);target=s.analysis.power(r);waves=np.tile(x,(4,1))
        for coord in ('frequency','harmonic'):
            curve=s.fit([(target,p,200.,1.)],coord)
            self.assertTrue(np.isfinite(curve['db']).all());self.assertLessEqual(max(abs(np.array(curve['db']))),12)
            np.testing.assert_array_equal(s.filter(waves,200.,coord,curve['db'],0),waves)
            corrected=s.filter(waves,200.,coord,curve['db'],1);balanced,gain=s.preserve_energy(corrected,waves)
            self.assertAlmostEqual(float(np.sum(balanced**2)/np.sum(waves**2)),1.,places=12)
            q=s.analysis.power(balanced[0]);self.assertLess(s.analysis.loss(target/target.sum(),q/q.sum()),s.analysis.loss(target/target.sum(),p/p.sum()))
            fir,hz,requested=s.coefficients(200.,coord,curve['db'],1)
            np.testing.assert_allclose(fir,fir[::-1],atol=1e-14)
            impulse=np.zeros((4,24000));impulse[:,[0,12000,23999]]=[1.,.5,-.3]
            expected=np.array([np.convolve(row,fir,'full')[512:24512] for row in impulse])
            np.testing.assert_allclose(s.filter(impulse,200.,coord,curve['db'],1),expected,atol=1e-12)
        with self.assertRaises(ValueError):s.fit([(np.zeros(4097),p,200.,1.)],'frequency')

    def test_texture_null_constant_control_and_sideband_frequencies(self):
        s=get_injector(SpectralBalanceConfig()).inject(SpectralBalanceAnalyzer);t=np.arange(24000)/24000;x=np.cos(2*np.pi*1000*t)
        np.testing.assert_array_equal(s.texture(x,80,0),x)
        for rate,mix in ((40,.2),(120,.5),(180,.5)):
            constant=np.tile(s.texture(x,rate,mix,True),(4,1));base=np.tile(x,(4,1));same,_=s.preserve_energy(constant,base)
            np.testing.assert_allclose(same,base,atol=1e-14)
            y=s.texture(x,rate,mix);fft=abs(np.fft.rfft(y))/12000
            self.assertAlmostEqual(fft[1000],1+mix/2,places=11)
            for f in (int(1000-rate),int(1000+rate)):self.assertAlmostEqual(fft[f],mix/4,places=11)

if __name__=='__main__':unittest.main()
