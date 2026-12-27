import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.box_response import (AirChamber, BoxResponseConfig, ResonatorPair,
                                     ResonatorResponse, SplitModes)


class BoxResponseTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(BoxResponseConfig())

    def test_passive_exchange_and_static_limit(self):
        pair = ResonatorPair(6., 70., 10., 5.)
        matrix = pair.generator()
        np.testing.assert_allclose(matrix+matrix.conj().T, np.diag([-12., -140.]))
        response = self.services.inject(ResonatorResponse)
        static = response.periodic(pair, 2., 0., 3, [0., .23])
        np.testing.assert_allclose(static[0], response.mobility(pair, .5))
        np.testing.assert_allclose(response.free(pair, 0.), [1., 0.])
        with self.assertRaises(ValueError):
            response.periodic(pair, 2., 1.1, 2, [0.])
        with self.assertRaises(ValueError):
            response.free(replace(pair, air_loss=-1.), .1)
        with self.assertRaises(ValueError):
            AirChamber(.01, .001, 0.).resonance(343., 0.)

    def test_split_limits(self):
        modes = self.services.inject(SplitModes)
        for group in ([1., 2.], [1., 2., 2.], [1., 2., np.inf]):
            with self.assertRaises(ValueError):
                modes.spacing(group)
        with self.assertRaises(ValueError):
            modes.pair(1., 2., 0., 0., [0.])

    def test_adverse_substitutions(self):
        class Static(ResonatorResponse):
            def periodic(self, pair, modulation_hz, depth, order, times_s):
                return super().periodic(pair, modulation_hz, 0., order, times_s)

            def mobility(self, pair, mass_kg):
                return super().mobility(replace(pair, detuning_hz=0.), mass_kg)

        class Fixed(SplitModes):
            def pair(self, center_hz, separation_hz, angle, loss, times_s):
                return super().pair(center_hz, separation_hz, np.pi/4, loss, times_s)

            def spacing(self, frequencies_hz):
                return frequencies_hz[0]

        class Broken(AcceptanceConfig):
            def get_resonator_response_class(self): return Static
            def get_split_modes_class(self): return Fixed

        stories = {s.id: s for s in read_stories()}
        for name in ('fan_aperture', 'celesta_box', 'tube_spacing', 'bell_pair'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
