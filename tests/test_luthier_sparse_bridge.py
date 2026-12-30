"""Reuse board quadrature within one injected assembly session."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_bridge import BridgeAssembler, BridgeString, Soundboard
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_sparse_bridge import MomentBridge, PreparedMomentBridge


class SparseBridgeTests(unittest.TestCase):
    def test_geometry_reuse_preserves_changed_strings_and_invalidates_on_board_edit(self):
        prepared = []

        class Observed(PreparedMomentBridge):
            def pin_masses(self, board):
                prepared.append(board)
                return super().pin_masses(board)

        class Selected(FamilyCandidateConfig):
            def get_bridge_assembler_class(self):
                return Observed

        def resolve():
            return get_injector(Selected()).inject(BridgeAssembler)

        standard = get_injector(FamilyCandidateConfig()).inject(BridgeAssembler)
        self.assertIs(type(standard), BridgeAssembler)
        model, second, oracle = resolve(), resolve(), MomentBridge()
        board = Soundboard()
        heavier = replace(board, bridge_kg=.032)
        note = BridgeString(330, .07, angle_rad=.24)
        moved = replace(note, hz=440, position=.36)
        axial = replace(moved, axial_hz=2800)
        for owner, layout, wire in (
            (model, board, note), (second, board, note),
            (model, board, moved), (model, heavier, moved),
            (second, board, moved), (model, heavier, axial),
            (model, board, note),
        ):
            actual = owner.assemble(layout, (wire,))
            expected = oracle.assemble(layout, (wire,))
            for field in ('mass', 'stiffness', 'damping', 'ports'):
                np.testing.assert_array_equal(getattr(expected, field), getattr(actual, field))
        self.assertEqual(prepared, [board, board, heavier, heavier, board])
