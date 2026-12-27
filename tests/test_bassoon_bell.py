from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bassoon_bell import BassoonBellConfig, TaperedReed, TaperRadiation, TaperVoice


class BassoonBellTests(unittest.TestCase):
    def test_delay_reset_and_bounds(self):
        voice = get_injector(BassoonBellConfig()).inject(TaperVoice)
        reed = TaperedReed(48000, 320, .95, .75, .5, .5)
        levels = np.full(719, .65)
        pressure, output = voice.render(reed, levels, 350.)
        np.testing.assert_array_equal(pressure[:320], 0.)
        self.assertGreater(pressure[320], 0.)
        self.assertGreater(np.linalg.norm(output), 0.)
        np.testing.assert_array_equal(voice.render(reed, np.zeros(719), 210.), 0.)
        np.testing.assert_array_equal(voice.render(reed, levels, 350.), (pressure, output))
        for breath, resonance in (([1.1], 240.), ([], 240.), ([.5], 24000.), ([np.nan], 500.)):
            with self.assertRaises(ValueError):
                voice.render(reed, breath, resonance)
        with self.assertRaises(ValueError):
            replace(reed, return_gain=1.)

    def test_frozen_output_and_pressure_leak(self):
        class Fixed(TaperRadiation):
            def render(self, reed, wave, breath, resonance_hz):
                return super().render(reed, wave, breath, 240.)

        class Coupled(TaperVoice):
            def render(self, reed, breath, resonance_hz):
                modified = replace(reed, smoothing=reed.smoothing*240/resonance_hz)
                return super().render(modified, breath, resonance_hz)

        class Frozen(AcceptanceConfig):
            def get_taper_radiation_class(self): return Fixed

        class Leak(AcceptanceConfig):
            def get_taper_voice_class(self): return Coupled

        story = next(s for s in read_stories() if s.id == 'taloneth_bassoon_bell')
        new_runner().run(story)
        for config in (Frozen, Leak):
            with self.subTest(config=config), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(config).run(story)
