"""Discriminating interventions for spatial marks, board contact and offline blending."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import new_runner, AcceptanceConfig
from submediant.board_contact import BoardContact
from submediant.luthier_acoustic_models import SurfaceTravel
from submediant.luthier_fault import SwitchConfig, BoundedSwitch


class ContactControls(unittest.TestCase):
    def test_quiet_frames_and_short_windows(self):
        solver = get_injector(SwitchConfig()).inject(BoundedSwitch)
        np.testing.assert_array_equal(solver.weights(np.array([0., 1., 0.]), .5), [.5, .5, 1.])
        with self.assertRaises(ValueError):
            solver.weights(np.zeros(119), 1/120)

    def test_omitted_forces_and_flat_switch_fail_the_comparisons(self):
        class FixedBoard(BoardContact):
            def motion(self, board, *args):
                return super().motion(replace(board, retreat_m_s=0.), *args)

        class AlwaysDown(SurfaceTravel):
            def engaged(self, mark, blocks, press, release):
                return super().engaged(mark, blocks, .001, 0.)

        class Uniform(BoundedSwitch):
            def weights(self, distance, cap):
                return np.linspace(0., 1., len(distance)+1)[1:]

        class Control(AcceptanceConfig):
            def get_board_contact_class(self): return FixedBoard
            def get_surface_travel_class(self): return AlwaysDown
            def get_bounded_switch_class(self): return Uniform

        stories = {s.id: s for s in read_stories()}
        for name, message in (("board_impact", "Unexpected contact"), ("pressure_marks", "surface_pressure"),
                              ("switch_headroom", "optimum_error")):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, message):
                new_runner(Control).run(stories["taloneth_"+name])
