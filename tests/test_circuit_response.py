"""Guard physical units, state ownership and replaceable circuit models."""
import unittest

import numpy as np
from pyiv import get_injector
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner

from submediant.circuit_response import (
    CapacitorBank, CircuitConfig, SeriesCircuit, SeriesLoad, TapScanner,
)


class CircuitTests(unittest.TestCase):
    def setUp(self):
        self.inject = get_injector(CircuitConfig()).inject

    def test_series_updates_are_atomic(self):
        model = self.inject(SeriesCircuit)
        load = SeriesLoad((100., 400.), 1e-8)
        revised = model.update(load, [(0, 500.), (None, 1e-7)])
        self.assertEqual(load, SeriesLoad((100., 400.), 1e-8))
        self.assertEqual(revised, SeriesLoad((500., 400.), 1e-7))
        for edits in [[(0, 0.)], [(2, 1.)], [(None, -1.)], [(1, 1.), (1, 2.)]]:
            with self.assertRaises(ValueError):
                model.update(load, edits)

    def test_scanner_wrap_and_center(self):
        scanner = self.inject(TapScanner)
        for phase in [.125, -.875, 1.125]:
            left, right = scanner.weights(5, phase)
            np.testing.assert_equal(left, [1, 0, 0, 0, 0])
            np.testing.assert_equal(right, [0, 0, 1, 0, 0])
        with self.assertRaises(ValueError):
            scanner.weights(1, .5)

    def test_component_state_is_local(self):
        bank = self.inject(CapacitorBank)
        columns = np.array([[1., 0.], [.5, 1.]])
        wave = bank.response(columns, [1., 0., 0.])
        np.testing.assert_equal(wave, [[1, 0], [.5, 1], [.25, .5]])
        np.testing.assert_equal(bank.response(columns, [0.]), [[0, 0]])
        for bad in (np.eye(1), np.ones((2, 3)), np.full((2, 2), np.nan)):
            with self.assertRaises(ValueError):
                bank.response(bad, [1.])

    def test_story_rejects_stale_or_reset_providers(self):
        class Stale(SeriesCircuit):
            def update(self, load, edits):
                return load

        class Mono(TapScanner):
            def weights(self, taps, turns):
                return np.repeat(super().weights(taps, turns)[:1], 2, axis=0)

        class Discharged(CapacitorBank):
            def response(self, unit_responses, drive_v):
                return np.outer(drive_v, unit_responses[0])

        class Broken(AcceptanceConfig):
            def get_series_circuit_class(self): return Stale
            def get_tap_scanner_class(self): return Mono
            def get_capacitor_bank_class(self): return Discharged

        stories = {story.id: story for story in read_stories()}
        for stage, metric in [('series_changes', 'resistance_ohm'), ('scanner_grid', 'weight_error'),
                              ('paired_voltages', 'state_error_v')]:
            with self.subTest(stage=stage), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(stories['taloneth_'+stage])
