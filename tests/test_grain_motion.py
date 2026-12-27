import unittest

import numpy as np
from pyiv import get_injector

from submediant.grain_motion import (GrainMotionConfig, GrainTravel, ScrapingTool,
                                     gap_distance, gap_statistics, tail_mode_hz)


class GrainTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(GrainMotionConfig())

    def test_statistics(self):
        gaps, burst = gap_statistics([0., 0., 1., 3.], 1.)
        np.testing.assert_array_equal(gaps, [0., 1., 2.])
        self.assertEqual(burst, 2.)
        self.assertEqual(gap_distance([1, 1, 2, 2], [2, 2, 3, 3]), .5)
        with self.assertRaises(ValueError):
            gap_statistics([.1, .09], .02)
        with self.assertRaises(ValueError):
            tail_mode_hz(np.zeros(16), 1000)

    def test_left_and_right_arrivals(self):
        tube = self.services.inject(GrainTravel)
        np.testing.assert_allclose(tube.impacts(1., [.5, .5], [-1., 1.], .5, 2.5),
                                   [.5, .5, 2.5, 2.5])
        for x, v in (([2.], [1.]), ([.2], []), ([.2], [np.inf])):
            with self.assertRaises(ValueError):
                tube.impacts(1., x, v, .5, 2.)

    def test_pin_relaunch_cancels_flight(self):
        tool = self.services.inject(ScrapingTool)
        self.assertEqual(tool.rebounds([.01, .011], .012, 10., .5, .002, .012), ())
        with self.assertRaises(ValueError):
            tool.rebounds([.01], .012, 10., 1., .002, .012)

    def test_contact_stages_reject_shifted_clocks(self):
        from acceptance.catalog import read_stories
        from acceptance.config import AcceptanceConfig, new_runner

        class Delay(GrainTravel):
            def impacts(self, *args):
                return super().impacts(*args) + .00001

        class Stiff(ScrapingTool):
            def slips(self, speed_m_s, stiffness_n_m, threshold_n, duration_s):
                return super().slips(speed_m_s, stiffness_n_m*1.1, threshold_n, duration_s)

        class WrongTiming(AcceptanceConfig):
            def get_grain_travel_class(self): return Delay
            def get_scraping_tool_class(self): return Stiff

        stories = {story.id: story for story in read_stories()}
        for name in ('taloneth_shaker_bursts', 'taloneth_scraper_contacts'):
            with self.subTest(name=name):
                new_runner().run(stories[name])
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(WrongTiming).run(stories[name])
