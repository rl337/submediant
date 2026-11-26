import unittest
import numpy as np
from pyiv import get_injector
from scripts.luthier_source_body_phrase import CaptureConfig,apply_frozen,stft
from submediant.luthier_phrase_combo import PhraseCombo
from submediant.luthier_harmonic_combo import HarmonicCombo

class FrozenSourceBodyTests(unittest.TestCase):
    def test_captured_operator_reproduces_body_and_is_linear(self):
        t=np.arange(24000)/24000;s=np.sin(2*np.pi*220*t)+.1*np.sin(2*np.pi*1320*t)
        base=np.array([s,s*.5,-s,s*.2]);ref=np.sin(2*np.pi*220*t)+.5*np.sin(2*np.pi*1320*t)
        events=[dict(index=0,start=0,end=24000,pitch_frames=[0,23999],pitch_hz=[220.,220.])]
        inj=get_injector(CaptureConfig());y,proof=inj.inject(PhraseCombo).render(ref,base,events)
        bank=np.zeros(stft(base).shape[-2:])
        for ix,field in inj.inject(HarmonicCombo).fields:bank[:,ix]=field
        frozen=bank.copy();c=proof['energyCompensation']
        np.testing.assert_array_equal(apply_frozen(base,bank,c),y)
        q=apply_frozen(s,bank,c);np.testing.assert_allclose(apply_frozen(s*.4,bank,c),q*.4,atol=2e-15)
        np.testing.assert_array_equal(bank,frozen)
        np.testing.assert_allclose(apply_frozen(s,np.zeros_like(bank),1.),s,atol=1e-15)
        with self.assertRaises(ValueError):apply_frozen(s,bank[:,:-1],c)

if __name__=='__main__':unittest.main()
