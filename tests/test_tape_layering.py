"""A floor marking cannot occlude hardware or patch cords in either skin."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from submediant.instrument_rig import draw_instrument_rig
from submediant.visual import Board, font, _scope, _meter, _tube, _gain, _slice, _time, _columns


class TapeLayeringTests(unittest.TestCase):
    def test_floor_tape_precedes_every_shadow_wire_and_plug(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is optional")

        samples = np.full(800, 100, dtype=np.int32)
        trace = SimpleNamespace(start_frame=0, stop_frame=800, nodes=[],
                                signals={"music": samples, "room": samples, "output": samples})
        for skin, marker in (("atomcore", "painter_tape_label"), ("led-city", "tape_label")):
            for view in ("overview", "circuit"):
                with self.subTest(skin=skin, view=view):
                    order = []
                    board = Board(trace, skin, "Fixture")
                    board.instruments = [SimpleNamespace(
                        key="music/channel", label="Device", kind="music", start_frame=0,
                        settings=(), nodes=(), samples=samples)]
                    board._floor = Image.new("RGB", (1280, 720))
                    with patch("submediant.chalk." + marker, side_effect=lambda *_a, **_kw: order.append("tape")), \
                         patch("submediant.rig_geometry.CaseLayers.shadow", side_effect=lambda *_a: order.append("shadow")), \
                         patch("submediant.physical._cable", side_effect=lambda *_a, **_kw: order.append("cable")), \
                         patch("submediant.physical._plug", side_effect=lambda *_a: order.append("plug")):
                        if view == "circuit":
                            board.image(0, 800)
                        else:
                            helpers = (font, _scope, _meter, board._spectrum, _tube, _gain, _slice, _time, _columns)
                            draw_instrument_rig(board, 0, 800, helpers)
                    self.assertEqual(order.count("tape"), 2)
                    self.assertEqual(order[:2], ["tape", "tape"])
                    self.assertIn("shadow", order)
                    self.assertIn("cable", order)
                    self.assertIn("plug", order)
