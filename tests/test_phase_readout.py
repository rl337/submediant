import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.head_waves import HeadWaveConfig, PhaseReadout


class PhaseReadoutTests(unittest.TestCase):
    def test_invalid_clock_and_alignment(self):
        service = get_injector(HeadWaveConfig()).inject(PhaseReadout)
        with self.assertRaises(ValueError):
            service.observe([90, 90], [80, 80], [0, 1], 24000)
        for samples in ([0, 1], [1, np.nan], [1], [1, 1, 1]):
            with self.assertRaises(ValueError):
                service.frequency(samples, [0, 0], 24000)
        with self.assertRaises(ValueError):
            service.frequency([1, 1], [0, 0], 0)

    def test_modulated_phase_is_not_carrier_phase(self):
        class Blind(PhaseReadout):
            def frequency(self, observed, offset_rad, rate_hz):
                return super().frequency(observed, np.zeros_like(offset_rad), rate_hz)

        class Adverse(AcceptanceConfig):
            def get_phase_readout_class(self): return Blind

        story = next(s for s in read_stories() if s.id == 'taloneth_carrier_glide')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
