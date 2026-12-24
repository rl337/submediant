"""Mechanical invariants and numerical controls for the Luthier2 experiments."""
import unittest

import numpy as np

from scripts import luthier2_probe as probe


class Luthier2Tests(unittest.TestCase):
    def test_disconnected_strings_are_independent(self):
        hz = np.arange(190, 261)
        free = probe.mobility(hz, spring=0)
        np.testing.assert_array_equal(free[:, 1, 0], 0)
        np.testing.assert_array_equal(free[:, 0, 0], probe.mobility(hz, loss=120, spring=0)[:, 0, 0])
        self.assertGreater(probe.bridge_study()[0]['damped_drive_change'], .01)

    def test_reciprocal_passive_ports_and_local_reduction_error(self):
        rows = probe.bridge_study()
        for row in rows:
            self.assertLess(row['reciprocity_max'], 1e-10)
            self.assertGreater(row['minimum_real_eigenvalue'], 0)
        self.assertLess(rows[1]['preview_transfer_error'][1], .01)
        self.assertGreater(rows[3]['preview_transfer_error'][1], .9)

    def test_retuning_exposes_missing_modes(self):
        rows = probe.register_study()
        self.assertGreater(rows[-1]["two_mode_error"], .9)
        self.assertLess(rows[-1]["nearest_two_error"], rows[-1]["two_mode_error"])

    def test_condition_identity_and_replay(self):
        base = probe.GuitarPhysicsModel()
        self.assertIs(probe.conditioned(base, 1, 1, 0), base)
        def times(order, seed):
            return {i: probe.conditioned(base, seed, i, .5).fundamental_t60_seconds for i in order}
        values = times(range(1, 7), 17)
        self.assertEqual(values, times(range(6, 0, -1), 17))
        self.assertNotEqual(values, times(range(1, 7), 18))
        self.assertTrue(all(0 < t < base.fundamental_t60_seconds for t in values.values()))

    def test_pickup_open_parity(self):
        rows = probe.guitar_study()['placements']
        self.assertEqual(rows[0]['coefficient_change'], 0)
        self.assertGreater(rows[-1]['coefficient_change'], .5)

    def test_native_contact_and_convergence(self):
        rows = probe.hammer_study()
        self.assertEqual(len(rows), 30)
        self.assertEqual(sum(not r['released'] for r in rows if r['rate_hz'] == 96000), 4)
        for first in range(0, len(rows), 5):
            case = rows[first:first+5]
            self.assertTrue(all(r['released'] == r['reference_released'] for r in case))
            self.assertLess(case[-1]['force_error'], case[1]['force_error'])

    def test_energy_accounting_and_frequency_mapping(self):
        for center in (220., 360., 800.):
            row = probe.step_study(center)
            self.assertEqual(row, probe.step_study(center, block=37))
            self.assertLess(row['worst_balance_j'], 1e-16)
            self.assertLess(row['mapped_error'], 1e-9)
            self.assertLess(row['center_corrected_error'], row['physical_error'])
        free = probe.step_study(220., lossless=True)
        self.assertAlmostEqual(free['stored_j'], free['work_j'], delta=1e-16)
        self.assertEqual(free['dissipated_j'], 0)
        self.assertLess(probe.step_study(220., spring=0.)['worst_balance_j'], 1e-16)
