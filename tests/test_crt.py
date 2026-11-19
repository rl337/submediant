import unittest

import numpy as np

from submediant.crt import FFT_SIZE, FLOOR_DBFS, MAX_HZ, MIN_HZ, SAMPLE_RATE, spectrum_sweep


class CRTPresentationTests(unittest.TestCase):
    def test_sweeps_low_and_high_tones_at_expected_log_positions(self):
        for hz in (47, 440, 8800):
            with self.subTest(hz=hz):
                t = np.arange(FFT_SIZE)/SAMPLE_RATE
                signal = np.round(8192*np.sin(2*np.pi*hz*t))
                curve = spectrum_sweep(signal, 160)
                bins = np.geomspace(MIN_HZ, MAX_HZ, len(curve))
                peak = bins[np.argmax(curve)]
                self.assertLess(abs(np.log(peak/hz)), .13)
                self.assertAlmostEqual(float(curve.max()), -12.04, delta=1.5)

    def test_silence_and_short_history_at_display_floor(self):
        self.assertTrue((spectrum_sweep(np.zeros(FFT_SIZE)) == FLOOR_DBFS).all())
        self.assertTrue((spectrum_sweep(np.ones(4)) == FLOOR_DBFS).all())
