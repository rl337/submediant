"""Adverse controls for drum planning, strike shape and air loading."""
from dataclasses import replace
import unittest
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_acoustic_models import MembraneProjection
from submediant.luthier_panel import FiniteWidthBridge
from submediant.player_reach import (LiftLimits, LimbPlanner, PlayerReachConfig, StickPreparation,
                                     StraightReach)


class PreparationTests(unittest.TestCase):
    def test_nonuniform_timing_and_opening_hand(self):
        plan = get_injector(PlayerReachConfig()).inject(StickPreparation).plan
        limits = LiftLimits(100, 2000, 24)
        self.assertEqual(limits.available(24), 0.)
        self.assertEqual(limits.available(48), 1.)
        self.assertEqual(plan('L', (0,), (30,), limits), 'L')
        self.assertEqual(plan('LLL', (0, 48, 2448), (30, 30, 100), limits), 'LRL')
        with self.assertRaises(ValueError):
            plan('RL', (1, 0), (30, 100), limits)
        with self.assertRaises(ValueError):
            replace(limits, height_mm=0)

    def test_planner_substitutions(self):
        class Unchanged(StickPreparation):
            def plan(self, preferred, frames, heights_mm, limits):
                return preferred

        class PinFirst(LimbPlanner):
            def assign(self, tasks, *args, **kwargs):
                first = replace(tasks[0], required=tasks[0].reachable[0])
                return super().assign((first, *tasks[1:]), *args, **kwargs)

        class Fixed(StraightReach):
            def duration(self, *args):
                return 2880

        class Biased(AcceptanceConfig):
            def get_stick_preparation_class(self): return Unchanged
            def get_reach_policy_class(self): return Fixed
            def get_limb_planner_class(self): return PinFirst

        stories = {s.id: s for s in read_stories()}
        for name, failure in [('plan_accent', 'matches'), ('prepared_hand', 'status'),
                              ('stick_travel', 'earliest')]:
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, failure):
                new_runner(Biased).run(stories['taloneth_'+name])

    def test_geometry_substitutions(self):
        class WrongOrientation(MembraneProjection):
            def project(self, **kwargs):
                return super().project(**kwargs)*[1, -1]

        class FixedNeck(FiniteWidthBridge):
            def assemble(self, board, strings):
                return super().assemble(replace(board, neck_m=.05), strings)

        class Biased(AcceptanceConfig):
            def get_membrane_projection_class(self): return WrongOrientation
            def get_finite_width_bridge_class(self): return FixedNeck

        stories = {s.id: s for s in read_stories()}
        for name, failure in [('drum_patch', 'signed_error'), ('vent_length', 'rigid_error_hz')]:
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, failure):
                new_runner(Biased).run(stories['taloneth_'+name])
