"""Check numerical domains and ensure bad providers fail the relevant story."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.loop_phase import LoopPhaseConfig, LoopTuning, SpringPath, WaveObservation


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(LoopPhaseConfig())

    def test_phase_and_gain_domains(self):
        tuner = self.services.inject(LoopTuning)
        with self.assertRaises(ValueError):
            tuner.modes(8., 4, .5, .5, True)
        with self.assertRaises(ValueError):
            tuner.modes(9., 4, .5, .5, True)
        with self.assertRaises(ValueError):
            tuner.decay_gain(24, 24000., 2., .9996)

    def test_boundary_and_polarity(self):
        wave = self.services.inject(WaveObservation)
        self.assertEqual(wave.echoes([-.5], 6, 2)[0, 2], .5)
        with self.assertRaises(ValueError):
            wave.echoes([1.], 8, 8)
        with self.assertRaises(ValueError):
            wave.mesh_angle(4, 4, 1, 4)
        with self.assertRaises(ValueError):
            wave.pickup([0., 1.], 0)

    def test_rest_and_stability(self):
        path = self.services.inject(SpringPath)
        ports, energy = path.propagate([2.]*3, 100., 10., 200., 150., 0., 24000., 10, True)
        self.assertFalse(np.any(ports) or np.any(energy))
        with self.assertRaises(ValueError):
            path.propagate([2.]*3, 100., 10., 200., 150., 1., 500., 10, True)

    def test_adverse_substitutions(self):
        class Nominal(LoopTuning):
            def modes(self, period, count, pole, mix, correct):
                return super().modes(period, count, pole, mix, False)

            def decay_gain(self, period, rate, t60_s, return_gain):
                return .001**(period/(rate*t60_s))

        class SinglePoint(WaveObservation):
            def pickup(self, motion, gap):
                return motion[gap:]

        class Detached(SpringPath):
            def propagate(self, rates, stretch, bending, donor_hz, receiver_hz, speed,
                          rate, frames, coupled):
                return super().propagate(rates, stretch, bending, donor_hz, receiver_hz,
                                         speed, rate, frames, False)

        class Broken(AcceptanceConfig):
            def get_loop_tuning_class(self): return Nominal
            def get_spring_path_class(self): return Detached

        class WrongPickup(AcceptanceConfig):
            def get_wave_observation_class(self): return SinglePoint

        stories = {s.id: s for s in read_stories()}
        for key in ('tuned_loop', 'separate_returns', 'string_tails', 'remote_spring'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(WrongPickup if key == 'separate_returns' else Broken).run(story)
