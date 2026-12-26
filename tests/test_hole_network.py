"""Adversarial service substitutions for grid, radiation and wall studies."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.hole_network import (ExteriorNetwork, GridJunction, OpenJunction, ThermalState,
                                      WallPropagation)
from submediant.wind_acoustics import AirProperties, Cylinder, SplitPort


class HoleNetworkTests(unittest.TestCase):
    def test_domain_limits(self):
        inj = get_injector(AcceptanceConfig())
        air, tube = AirProperties(), Cylinder(.43, .008)
        with self.assertRaises(ValueError):
            port = SplitPort(Cylinder(.015, .004), .5)
            inj.inject(GridJunction).impedance(tube, port, .1, .2, [1300], 1)
        with self.assertRaises(ValueError):
            state = ThermalState(air, 1.4, .001, .71)
            inj.inject(WallPropagation).impedance(tube, state, [300], [.01], .1, walls=True)
        network = inj.inject(ExteriorNetwork)
        hole = OpenJunction(.1, np.ones(1), np.zeros(1), np.ones(1))
        with self.assertRaises(ValueError):
            network.impedance(tube, air, [300], (hole, hole), .1, coupled=True)
        with self.assertRaises(ValueError):
            network.impedance(tube, air, [300, 350], (hole,), .1, coupled=False)

    def test_bare_matched_tube(self):
        network = get_injector(AcceptanceConfig()).inject(ExteriorNetwork)
        for coupled in [True, False]:
            result = network.impedance(Cylinder(.43, .008), AirProperties(), [110, 190],
                                       (), 1., coupled=coupled)
            np.testing.assert_allclose(result, 1., rtol=1e-14)

    def test_substitution(self):
        class Snapped(GridJunction):
            def impedance(self, tube, port, position_m, cell_m, *args):
                return super().impedance(tube, port, round(position_m/cell_m)*cell_m,
                                         cell_m, *args)

        class Isolated(ExteriorNetwork):
            def impedance(self, *args, **kwargs):
                return super().impedance(*args, coupled=False)

        class Dry(WallPropagation):
            def impedance(self, *args, **kwargs):
                return super().impedance(*args, walls=False)

        class Broken(AcceptanceConfig):
            def get_grid_junction_class(self): return Snapped
            def get_exterior_network_class(self): return Isolated
            def get_wall_propagation_class(self): return Dry

        stories = {s.id: s for s in read_stories()}
        for key in ['junction_position', 'neighboring_holes', 'retuned_holes', 'boundary_layer']:
            story = stories['taloneth_'+key]
            with self.subTest(key=key):
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
