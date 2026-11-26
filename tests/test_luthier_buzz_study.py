import unittest
import numpy as np
from scripts.luthier_buzz_study import interior_spectra,note_power,pitch_span


class BuzzStudyTests(unittest.TestCase):
    def test_window_edge_pitch_extrema(self):
        track=np.array([[0.,500.],[240.,400.],[480.,300.]])
        self.assertEqual(pitch_span(track,120,360),(350.,450.))
        self.assertEqual(pitch_span(track,100,110),(454.1666666666667,458.3333333333333))

    def test_harmonic_union_noise_and_gain(self):
        frames=24000;t=np.arange(frames)/24000
        reference=np.sin(2*np.pi*400*t)+.2*np.sin(2*np.pi*3200*t)
        f0=np.column_stack((np.arange(0,frames,240),np.full(100,400.)))
        note=dict(start_frame=0,duration_frames=frames)
        plain=interior_spectra(reference,reference,note,f0)
        scaled=interior_spectra(reference,reference*3,note,f0)
        noisy=interior_spectra(reference,reference+np.random.default_rng(1).normal(0,.2,frames),note,f0)
        self.assertTrue(plain['available']);self.assertLess(plain['summary']['predicted']['offFraction'],.001)
        self.assertAlmostEqual(plain['summary']['predicted']['offFraction'],scaled['summary']['predicted']['offFraction'])
        self.assertAlmostEqual(plain['summary']['predicted']['highHarmonicFraction'],.04/1.04,places=3)
        self.assertGreater(noisy['summary']['predicted']['offFraction'],plain['summary']['predicted']['offFraction']+.01)
        self.assertEqual(noisy['validWindows'],plain['validWindows'])
        self.assertTrue(all(r['startFrame']>=1440 and r['stopFrame']<=frames-960 for r in plain['windows']))

    def test_short_and_invalid_f0_are_unavailable(self):
        x=np.ones(4000);f0=np.column_stack((np.arange(0,4000,240),np.full(17,400.)))
        r=interior_spectra(x,x,dict(start_frame=0,duration_frames=4000),f0)
        self.assertFalse(r['available'])
        x=np.ones(24000);f0=np.column_stack((np.arange(0,24000,240),np.zeros(100)))
        self.assertFalse(interior_spectra(x,x,dict(start_frame=0,duration_frames=24000),f0)['available'])
        for bad in (1e-30,float('nan'),float('inf'),2100):
            f0[:,1]=bad
            self.assertFalse(interior_spectra(x,x,dict(start_frame=0,duration_frames=24000),f0)['available'])

    def test_calibration_is_equal_note_weighted(self):
        p=dict(roles={'fit':[1,2]},track={'notes':[dict(index=1,start_frame=0,duration_frames=10),dict(index=2,start_frame=10,duration_frames=100)]})
        x=np.r_[np.ones(10),np.full(100,2.)]
        self.assertEqual(note_power(x,p,'fit'),2.5)
        with self.assertRaises(ValueError):note_power(np.zeros_like(x),p,'fit')


if __name__=='__main__':unittest.main()
