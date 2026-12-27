import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bar_impact import BarImpactConfig, BarMotion, BarStrike, ImpactBank


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(BarImpactConfig())

    def test_contact_domain_and_release(self):
        strike = self.services.inject(BarStrike)
        for speed, ticks, k in ((1., 192, 80000.), (0., 2, 80000.), (0., 192, 1e12)):
            with self.assertRaises(ValueError):
                strike.contact(300., .04, .01, k, speed, 1., 24000, ticks, 1)
        result = strike.contact(300., .04, .01, 80000., 0., 1., 24000, 192, 16)
        self.assertGreater(result.samples_n.max(), 0.)
        self.assertEqual(result.samples_n.min(), 0.)
        self.assertFalse(result.samples_n[int(np.ceil(result.separation_s*24000)):].any())

    def test_reject_unobservable_inputs(self):
        bank = self.services.inject(ImpactBank)
        with self.assertRaises(ValueError):
            bank.fit(np.ones((32, 2)), np.ones(32))
        with self.assertRaises(ValueError):
            bank.responses([12000.], [.25], [1.], 24000)
        with self.assertRaises(ValueError):
            self.services.inject(BarMotion).pair(300., 300., 1., 24000, 1200)

    def test_adverse_dependencies(self):
        class Resting(BarStrike):
            def contact(self, hz, bar_kg, tip_kg, stiffness_n_m, bar_m_s, *args):
                return super().contact(hz, bar_kg, tip_kg, stiffness_n_m, 0., *args)

        class Center(BarMotion):
            def pickup(self, motion, transverse, longitudinal):
                return motion[0]

        class Misplaced(ImpactBank):
            def responses(self, hz, t60_s, drive, rate):
                return super().responses(hz*1.01, t60_s, drive, rate)

        class Equal(ImpactBank):
            def fit(self, responses, samples):
                return np.ones(responses.shape[1])/responses.shape[1]

        class Broken(AcceptanceConfig):
            def get_bar_strike_class(self): return Resting
            def get_bar_motion_class(self): return Center
            def get_impact_bank_class(self): return Misplaced

        class BrokenFit(AcceptanceConfig):
            def get_impact_bank_class(self): return Equal

        stories = {s.id: s for s in read_stories()}
        for name, config in [('bar_restrike', Broken), ('bar_axes', Broken),
                             ('bar_tube', Broken), ('impact_gains', BrokenFit)]:
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(config).run(story)
