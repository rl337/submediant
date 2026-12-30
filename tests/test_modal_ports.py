"""Independent limiting cases and adverse replacements for mechanical ports."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_bridge import BridgeAssembler, BridgeString, Soundboard
from submediant.modal_ports import BaffledPanelReceiver, DelayLattice, HeldMidpoint, ModalPortsConfig, PlateContact
from submediant.string_response import MidpointBridge


class ModalPortTests(unittest.TestCase):
    def setUp(self):
        self.injector = get_injector(ModalPortsConfig())

    def test_one_substep_is_the_existing_midpoint(self):
        system = self.injector.inject(BridgeAssembler).assemble(Soundboard(), (BridgeString(220, .4),))
        original = self.injector.inject(MidpointBridge).compile(system)
        refined = self.injector.inject(HeldMidpoint)
        single = refined.compile(system, 1)
        np.testing.assert_allclose(single.transition, original.transition, atol=1e-10)
        np.testing.assert_allclose(single.drive, original.drive, atol=1e-12)
        with self.assertRaises(ValueError):
            refined.compile(system, 0)

    def test_centered_point_and_unresolved_footprint(self):
        patch = self.injector.inject(PlateContact)
        def load(center):
            return patch.project((4, 4), .01, center, .005, 2., ((1, 1), (2, 1)))
        centered = load((.02, .02))
        np.testing.assert_allclose(centered.force_n, [2., 0.], atol=1e-13)
        np.testing.assert_allclose(centered.slope_n_m, [0., 0.], atol=1e-13)
        with self.assertRaisesRegex(ValueError, 'Unresolved contact'):
            load((.015, .015))

    def test_reset_power_and_reject_active_scattering(self):
        line = self.injector.inject(DelayLattice)
        for _ in range(2):
            trace = line.impulse((3,), -np.eye(1), np.ones(1), 0., 7)
            np.testing.assert_array_equal(trace.outgoing[:, 0], [1, 0, 0, -1, 0, 0, 1])
            np.testing.assert_array_equal(trace.stored_energy, np.ones(7))
        with self.assertRaisesRegex(ValueError, 'orthogonal'):
            line.impulse((3,), 1.01*np.eye(1), np.ones(1), 0., 7)

    def test_panel_receiver_scales_distance_with_phase_delay(self):
        receiver = self.injector.inject(BaffledPanelReceiver)
        board = Soundboard()
        profile = receiver.coefficients(board, [343.], (0., 0.), 10.)
        # Half a wavelength farther in the same direction reverses pressure.
        farther = receiver.coefficients(board, [343.], (0., 0.), 10.5)
        np.testing.assert_allclose(farther, -profile*10/10.5, atol=1e-12)
        for hz, view, distance in (([], (0., 0.), 1.), ([0.], (0., 0.), 1.),
                                   ([123.], (1., 1.), 1.), ([123.], (0., 0.), 0.)):
            with self.assertRaises(ValueError):
                receiver.coefficients(board, hz, view, distance)

    def test_panel_receiver_rejects_dropped_direction(self):
        class Axial(BaffledPanelReceiver):
            def coefficients(self, board, frequencies_hz, view_xy, distance_m):
                return super().coefficients(board, frequencies_hz, (0., 0.), distance_m)

        class Broken(AcceptanceConfig):
            def get_panel_receiver_class(self): return Axial

        story = next(s for s in read_stories() if s.id == 'taloneth_panel_pressure')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected error'):
            new_runner(Broken).run(story)

    def test_mutations_reach_real_operations(self):
        class SingleStep(HeldMidpoint):
            def compile(self, system, subdivisions):
                return super().compile(system, 1)

        class Blind(PlateContact):
            def project(self, *args):
                result = super().project(*args)
                return replace(result, slope_n_m=np.zeros_like(result.slope_n_m))

        class Lossless(DelayLattice):
            def impulse(self, delays, scattering, source, decay_db_s, frames):
                return super().impulse(delays, scattering, source, 0., frames)

        class Broken(AcceptanceConfig):
            def get_held_midpoint_class(self): return SingleStep
            def get_plate_contact_class(self): return Blind
            def get_delay_lattice_class(self): return Lossless
            def get_moment_bridge_class(self): return BridgeAssembler

        stories = {s.id: s for s in read_stories()}
        for name, metric in (('register_supports', 'sparse'), ('held_bridge', 'phase_ratio'),
                             ('plate_footprint', 'derivative_error_n_m'), ('wave_decay', 'echo_error')):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(stories['taloneth_'+name])
