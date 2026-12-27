import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.grip_cavity import (GripCavityConfig, MovingGrip, RoofCavity,
                                    TineBody, TineResponse, VentedBlock)


class GripCavityTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(GripCavityConfig())

    def test_node_crossing(self):
        grip = self.services.inject(MovingGrip)
        np.testing.assert_allclose(grip.remaining([1], [-1], [1], .1, 15), [np.exp(-1)])
        with self.assertRaises(ValueError):
            grip.remaining([1], [1], [-1], .1, -2)

    def test_invalid_loads(self):
        with self.assertRaises(ValueError):
            RoofCavity(.01, 300., .001, 0., .0002, 0.)
        box = self.services.inject(TineResponse)
        for rate, cover in [(44100, 1.1), (24000, 0.)]:
            with self.subTest(rate=rate, cover=cover), self.assertRaises(ValueError):
                box.render(TineBody(210., (), 1., 0.), [1.], rate, cover)

    def test_adverse_substitutions(self):
        class Fixed(MovingGrip):
            def remaining(self, energy, start, end, seconds, loss):
                return super().remaining(energy, start, start, seconds, loss)

        class AlwaysCoupled(VentedBlock):
            def frequencies(self, cavity, bulk_pa):
                return super().frequencies(cavity, 141120.)

        class Bare(TineResponse):
            def opening(self, body, cover, rate):
                return super().opening(body, 0., rate)

        class Adverse(AcceptanceConfig):
            def get_moving_grip_class(self): return Fixed
            def get_vented_block_class(self): return AlwaysCoupled
            def get_tine_response_class(self): return Bare

        stories = {s.id: s for s in read_stories()}
        for key in ('cowbell_grip', 'block_volume', 'aperture_loss', 'covered_tine'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(story)
