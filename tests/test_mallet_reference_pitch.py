"""Reference pitch checking rejects low-frequency artifacts without a MIDI search window."""
import unittest
import numpy as np
from submediant.mallet_transfer_study import estimate_reference_f0


class MalletReferencePitchTests(unittest.TestCase):
    def test_known_pitch_survives_dc_and_low_frequency_transient(self):
        t=np.arange(12000)/24000
        for frequency in (349.228,523.251,1679.44):
            with self.subTest(frequency=frequency):
                tone=.02*np.sin(2*np.pi*frequency*t)*np.exp(-t/.2)
                corrupted=tone+.3+.15*np.sin(2*np.pi*2*t)*np.exp(-t/.1)
                self.assertLess(abs(estimate_reference_f0(corrupted)-frequency),.5)

    def test_silent_or_constant_input_has_no_reference_pitch(self):
        for samples in (np.zeros(12000),np.ones(12000)*.2):
            with self.assertRaises(ValueError):estimate_reference_f0(samples)

    def test_strong_upper_partial_is_not_forced_to_expected_pitch(self):
        t=np.arange(12000)/24000;f=523.251
        samples=.001*np.sin(2*np.pi*f*t)+.1*np.sin(2*np.pi*2*f*t)
        detected=estimate_reference_f0(samples)
        self.assertLess(abs(detected-2*f),.5)
        self.assertGreater(abs(1200*np.log2(detected/f)),50)


if __name__=='__main__':unittest.main()
