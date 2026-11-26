import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_harmonic_detail import HarmonicDetailAnalyzer,HarmonicDetailConfig


class HarmonicDetailTests(unittest.TestCase):
    def test_conservation_stereo_and_known_spectral_changes(self):
        a=get_injector(HarmonicDetailConfig()).inject(HarmonicDetailAnalyzer)
        t=np.arange(24000)/24000;f=np.full(len(a.centers()),220.)
        base=np.sin(2*np.pi*220*t)+.2*np.sin(2*np.pi*1320*t)
        for window in (2048,4096):
            with self.subTest(window=window):
                power=a.powers(base,window);stereo=a.powers(np.column_stack((base,-base)),window)
                np.testing.assert_allclose(power,stereo,rtol=1e-14,atol=1e-15)
                d=a.partition(power,f,24);np.testing.assert_allclose(d['cells'].sum(axis=1),power.sum(axis=1),rtol=1e-14)
                summary=a.summarize(d,np.ones(len(f),bool))
                scaled=a.summarize(a.partition(a.powers(base*3,window),f,24),np.ones(len(f),bool))
                np.testing.assert_allclose(summary['meanShares'],scaled['meanShares'],atol=1e-14)
                bright=np.sin(2*np.pi*220*t)+.8*np.sin(2*np.pi*1320*t)
                b=a.summarize(a.partition(a.powers(bright,window),f,24),np.ones(len(f),bool))
                self.assertGreater(b['upperShare'],summary['upperShare']+.2)
                changed=np.sin(2*np.pi*220*t)+(.5+.45*np.sin(2*np.pi*8*t))*np.sin(2*np.pi*1320*t)
                c=a.summarize(a.partition(a.powers(changed,window),f,24),np.ones(len(f),bool))
                self.assertGreater(c['motionMedian'],summary['motionMedian']+.005)
                self.assertFalse(a.summarize(a.partition(a.powers(base*0,window),f,24),np.ones(len(f),bool))['available'])

    def test_missing_pitch_is_unavailable(self):
        a=get_injector(HarmonicDetailConfig()).inject(HarmonicDetailAnalyzer)
        p=a.powers(np.sin(np.arange(24000)),2048)
        d=a.partition(p,np.full(len(a.centers()),np.nan),24)
        self.assertFalse(a.summarize(d,np.ones(len(a.centers()),bool))['available'])
        for audio in (np.zeros(10),np.full(24000,np.nan),np.zeros((24000,3))):
            with self.subTest(shape=audio.shape),self.assertRaises(ValueError):a.powers(audio,2048)

    def test_flux_never_bridges_missing_frames(self):
        a=get_injector(HarmonicDetailConfig()).inject(HarmonicDetailAnalyzer)
        x=np.sin(2*np.pi*220*np.arange(24000)/24000)
        d=a.partition(a.powers(x,2048),np.full(len(a.centers()),220.),24)
        valid=np.zeros(len(a.centers()),bool);valid[:16:2]=True
        result=a.summarize(d,valid)
        self.assertTrue(result['available'])
        self.assertEqual(result['frames'],8)
        self.assertEqual(result['neighborPairs'],0)
        self.assertIsNone(result['motionMedian'])
        self.assertAlmostEqual(sum(result['meanShares']),1.)

if __name__=='__main__':unittest.main()
