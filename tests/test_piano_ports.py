from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.felt_contact import WirePatch
from submediant.piano_ports import PatchWork, PortTransfer, PianoPortsConfig


class PianoPortsTests(unittest.TestCase):
    def test_rectangular_hold_and_fresh_state(self):
        wire = WirePatch((100.,), .1, .5, 0.)
        patch = get_injector(PianoPortsConfig()).inject(PatchWork)
        self.assertIsNot(patch, get_injector(PianoPortsConfig()).inject(PatchWork))
        force = np.ones(5)
        expected = .5/.1*(2/(2*np.pi*100))**2
        self.assertAlmostEqual(patch.energies(wire, force, 1000)[0], expected)
        self.assertLess(patch.energies(wire, np.ones(10), 1000)[0], 1e-28)
        np.testing.assert_array_equal(force, 1.)
        for bad, rate in (([], 1000), ([0], 200), ([np.inf], 1000), ([[0]], 1000)):
            with self.assertRaises(ValueError):
                patch.energies(wire, bad, rate)

    def test_signed_ratios_and_floor(self):
        transfer = get_injector(PianoPortsConfig()).inject(PortTransfer)
        ratios = transfer.separate(2j, -2., 6., 6j, floor=0.)
        self.assertEqual((ratios.mobility, ratios.pressure_per_velocity,
                          ratios.output_per_pressure), (1j, -3., 1j))
        for value in (0., 1e-6, np.inf, np.nan):
            with self.assertRaises(ValueError):
                transfer.separate(1., 1., value, 1., floor=1e-6)

    def test_pressure_calibration_and_silent_drive(self):
        transfer = get_injector(PianoPortsConfig()).inject(PortTransfer)
        for impulse, response in ((0., [1]), (np.inf, [1]), (1., [0]), (1., []), (1., [np.nan])):
            with self.assertRaises(ValueError):
                transfer.radiate([1.], 24000, impulse_ns=impulse, pressure_pa=response)
        np.testing.assert_array_equal(
            transfer.radiate([0., 0.], 24000, impulse_ns=.001, pressure_pa=[0., 1.]), np.zeros(3))

    def test_substitutions(self):
        class Point(PatchWork):
            def energies(self, wire, force_n, rate_hz):
                return super().energies(replace(wire, width=0.), force_n, rate_hz)

        class Combined(PortTransfer):
            def radiate(self, force_n, rate_hz, **kwargs):
                return rate_hz*super().radiate(force_n, rate_hz, **kwargs)

            def separate(self, force, velocity, pressure, output, *, floor):
                result = super().separate(force, velocity, pressure, output, floor=floor)
                return replace(result, output_per_pressure=output/force)

        class Adverse(AcceptanceConfig):
            def get_patch_work_class(self): return Point
            def get_port_transfer_class(self): return Combined

        for name in ('taloneth_force_patch', 'taloneth_paired_receiver', 'taloneth_bridge_pressure'):
            story = next(s for s in read_stories() if s.id == name)
            with self.subTest(name=name):
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(story)
