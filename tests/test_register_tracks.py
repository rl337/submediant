"""Check finite propagation support, invalid data, and injected alternatives."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.vents import cylinder
from submediant.register_tracks import (GuideBreath, RegisterMeter, RegisterTracksConfig,
                                         VentGuide, VentTransfer)


class RegisterTrackTests(unittest.TestCase):
    def test_invalid_inputs(self):
        injector = get_injector(RegisterTracksConfig())
        with self.assertRaises(ValueError):
            VentGuide(cylinder(), 48000, .5, 1., 1.)
        with self.assertRaises(ValueError):
            injector.inject(RegisterMeter).read(np.zeros(48000), 48000, 12000)
        guide = VentGuide(cylinder(), 48000, 0., 1., 0.)
        with self.assertRaises(ValueError):
            injector.inject(VentTransfer).response(guide, [-1.])

    def test_causal_prefix_and_reset(self):
        voice = get_injector(RegisterTracksConfig()).inject(GuideBreath)
        guide = VentGuide(cylinder(), 48000, .125, .9997, .37)
        full = voice.blow(guide, 3300., 85., 12000)
        np.testing.assert_allclose(full[:391], 0., atol=1e-9)
        self.assertGreater(np.max(abs(full)), .01)
        np.testing.assert_allclose(full[:6000], voice.blow(guide, 3300., 85., 6000), atol=1e-8)
        np.testing.assert_array_equal(voice.blow(guide, 0., 85., 12000), np.zeros_like(full))

    def test_detect_replaced_paths(self):
        class Flat(VentTransfer):
            def response(self, guide, hz, **kwargs):
                return super().response(guide, hz, disperse=False)

        class Permissive(RegisterMeter):
            def read(self, *args):
                return super().read(*args, floor_db=-80.)

        class Stuck(GuideBreath):
            def blow(self, guide, pressure_pa, lip_hz, frames):
                return np.cos(np.arange(frames)*2*np.pi*40/guide.rate)

        class Broken(AcceptanceConfig):
            def get_vent_transfer_class(self): return Flat
            def get_register_meter_class(self): return Permissive
            def get_guide_breath_class(self): return Stuck

        stories = {s.id: s for s in read_stories()}
        for key in ('vent_dispersion', 'breath_persistence', 'vent_crossover'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)

    def test_tuning_history_and_invalid_paths(self):
        class FlatPitch(GuideBreath):
            def follow(self, guide, pressure_pa, tuning_hz):
                return super().follow(guide, pressure_pa, np.full(len(tuning_hz), tuning_hz[-1]))

        class FlatConfig(AcceptanceConfig):
            def get_guide_breath_class(self): return FlatPitch

        guide = VentGuide(cylinder(), 48000, .5, .9997, .37)
        voice = get_injector(RegisterTracksConfig()).inject(GuideBreath)
        for invalid in ([], [20., 501.], [np.nan], [np.inf], [[200.]]):
            with self.assertRaises(ValueError):
                voice.follow(guide, 3300., invalid)
        story = next(s for s in read_stories() if s.id == 'taloneth_approach_note')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(FlatConfig).run(story)

    def test_signed_flow_balance(self):
        voice = get_injector(RegisterTracksConfig()).inject(GuideBreath)
        impedance = 1.2e6
        for delta in (-4600., 0., 4600.):
            self.assertEqual(voice._flow_pressure(delta, impedance, 0.), 0.)
            for gap in (.25, 1., 2.):
                pressure = voice._flow_pressure(delta, impedance, gap)
                speed = np.sign(delta)*np.sqrt(2*abs(delta-pressure)/voice.transfer.density)
                expected = impedance*12e-3*.3e-3*gap*speed
                self.assertAlmostEqual(pressure, expected)
