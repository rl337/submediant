import unittest

import numpy as np
from pyiv import get_injector

from acceptance.branches import BranchesActions
from acceptance.config import AcceptanceConfig
from submediant.register_tracks import RegisterMeter


class BranchMapTests(unittest.TestCase):
    def test_harmonic_and_freshness(self):
        a, b = (get_injector(AcceptanceConfig()).inject(RegisterMeter) for _ in range(2))
        self.assertIsNot(a, b)
        t = np.arange(12000)/12000
        loud = 2*np.sin(2*np.pi*360*t)
        mixed = loud+np.sin(2*np.pi*120*t)
        args = dict(rate=12000, window=3000, band=(70., 450.))
        self.assertTrue(a.periodic(loud, **args))
        self.assertEqual(a.read(mixed, **args).state, 'sustained')
        self.assertFalse(a.periodic(mixed, **args))
        self.assertTrue(b.periodic(loud, **args))
        with self.assertRaises(ValueError):
            a.periodic(loud, **args, minimum=1.1)

    def test_injected_peak_only_meter(self):
        class PeakOnly(RegisterMeter):
            def periodic(self, samples, *args, **kwargs):
                return self.read(samples, *args, **kwargs).state == 'sustained'

        class Override(AcceptanceConfig):
            def get_register_meter_class(self): return PeakOnly

        action = get_injector(Override()).inject(BranchesActions)
        t = np.arange(12000)/12000
        mixed = np.sin(2*np.pi*120*t)+2*np.sin(2*np.pi*360*t)
        self.assertTrue(action.meter.periodic(mixed, 12000, 3000, band=(70., 450.)))
