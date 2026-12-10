"""Check modal patch radiation at normal incidence and finite phase angle."""
import unittest

import numpy as np

from scripts.piano_bridge_radiation import sine_integral, transfers
from submediant.piano_physical_observation import PianoPanelObservation


class PianoBridgeRadiationTests(unittest.TestCase):
    def test_patch_integral_matches_quadrature(self):
        length = 1.65
        modes = np.array([1, 2, 5, 5])
        k = np.array([0., 5*np.pi/length, 32.])
        x = np.linspace(0,length,30001)
        y = (np.exp(1j*k[:,None,None]*x)*
             np.sin(np.pi*modes[None,:,None]*x/length))
        expected = (y[...,1:]+y[...,:-1]).sum(axis=-1)*length/(2*(len(x)-1))
        np.testing.assert_allclose(sine_integral(modes,length,k),expected,atol=2e-8)
        self.assertAlmostEqual(sine_integral(modes,length,k)[0,0].real,2*length/np.pi)
        self.assertAlmostEqual(abs(sine_integral(modes,length,k)[0,1]),0.)

    def test_mobility_is_passive_and_radiation_depends_on_view(self):
        results=transfers(PianoPanelObservation(),np.array([2200.,3650.]),12000.)
        a=results['nominal']
        self.assertTrue(np.all(a['mobility'].real>0))
        self.assertFalse(np.allclose(a['mobility'],results['across']['mobility']))
        self.assertFalse(np.allclose(a['radiation']['normal'],a['radiation']['45-deg-width']))
