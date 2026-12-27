import unittest
from math import exp

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_recovery import BowFriction, BowRecoveryConfig, LayerCooling


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(BowRecoveryConfig())

    def test_friction_domain(self):
        law = self.services.inject(BowFriction)
        for gain in (-1., 2.25, float('nan')):
            with self.assertRaises(ValueError):
                law.solve(.1, gain, 100., 0.)
        limited = law.solve(.25, 1., 100., -.1, max_steps=1)
        self.assertFalse(limited.converged)
        self.assertEqual(limited.residual_m_s, -.25)
        self.assertEqual(law.solve(0., 1., 100., .1).velocity_m_s, 0.)

    def test_film_limits(self):
        film = self.services.inject(LayerCooling)
        self.assertEqual(film.retain(0., .12, 1), 1.)
        self.assertEqual(film.retain(1000., .12, 64), 0.)
        with self.assertRaises(ValueError):
            film.retain(-.1, .12, 10)

    def test_stages_reject_shortcuts(self):
        class SingleRate(LayerCooling):
            def retain(self, seconds, slow_s, modes):
                return exp(-seconds/slow_s)

        class EarlyStop(BowFriction):
            def solve(self, drive_m_s, gain, curvature, previous_m_s, **kwargs):
                return super().solve(drive_m_s, gain, curvature, previous_m_s, max_steps=1)

        class Broken(AcceptanceConfig):
            def get_layer_cooling_class(self): return SingleRate
            def get_bow_friction_class(self): return EarlyStop

        stories = {s.id: s for s in read_stories()}
        for key in ('reversal_root', 'rosin_rest'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
