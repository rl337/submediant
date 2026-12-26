"""Check support boundaries and injectable alternatives on live stories."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.piano_support import (ControlStops, HousingRadiation, PanelCell, PianoSupportConfig,
                                      ShearLayer, ShearPanel, StopImpulse)


class PianoSupportTests(unittest.TestCase):
    def setUp(self):
        self.providers = get_injector(PianoSupportConfig())

    def test_overlapping_tags_contribute_separately(self):
        layer = ShearLayer(.02, 100., 2e8, 3e8, .3)
        cells = ((PanelCell(), PanelCell(rib=layer)),
                 (PanelCell(bridge=layer), PanelCell(layer, layer)))
        p = self.providers.inject(ShearPanel).assemble(layer, cells, .5, .5, 0.)
        self.assertEqual(p.cell_masses_kg, (.5, 1., 1., 1.5))
        with self.assertRaises(ValueError):
            self.providers.inject(ShearPanel).assemble(layer, (cells[0], (PanelCell(),)), .5, .5, 0.)

    def test_hits_and_causal_observation(self):
        stops = self.providers.inject(ControlStops)
        trace = stops.trace([0, 1, 2, 3], [0., .005, .01, .01], .01, .1, .5, .3)
        self.assertEqual(trace.switches_s, (1.,))
        self.assertEqual(trace.arrivals, (StopImpulse(2., .0005),))
        with self.assertRaises(ValueError):
            stops.trace([0, 1, 1], [0., .005, .01], .01, .1, .5, .3)
        housing = self.providers.inject(HousingRadiation)
        pressure = housing.pressure(trace.arrivals, [1., 2., 2.001], mode_hz=220, loss_per_s=5.,
                                    mass_kg=1., area_m2=.02, distance_m=1., density_kg_m3=1.2)
        self.assertEqual(pressure[0], 0.)
        self.assertTrue(np.all(pressure[1:] != 0.))

    def test_provider_substitutions(self):
        class WrongTag(ShearPanel):
            def assemble(self, board, cells, *params):
                moved = tuple(tuple(replace(c, rib=row[1].rib if c.bridge else None)
                                    for c in row) for row in cells)
                return super().assemble(board, moved, *params)

        class FixedDistance(HousingRadiation):
            def pressure(self, arrivals, times, **options):
                return super().pressure(arrivals, times, **dict(options, distance_m=1.))

        class NoMemory(ControlStops):
            def trace(self, times, positions, depth, mass, *args):
                return super().trace(times, positions, depth, mass, .5, .5)

        class Broken(AcceptanceConfig):
            def get_shear_panel_class(self): return WrongTag
            def get_housing_radiation_class(self): return FixedDistance

        class SingleThreshold(AcceptanceConfig):
            def get_control_stops_class(self): return NoMemory

        stories = {story.id: story for story in read_stories()}
        for key, config in [('board_grain', Broken), ('control_stops', Broken),
                            ('control_stops', SingleThreshold)]:
            with self.subTest(key=key, config=config):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(config).run(story)
