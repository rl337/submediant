"""An Atomcore hardware face doesn't turn into a different panel mid-song."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from submediant.instruments import instrument_groups
from submediant.instrument_rig import draw_instrument_rig
from submediant.sequence import replay
from submediant.trace import RenderTrace
from submediant.visual import Board, font, _scope, _meter, _tube, _gain, _slice, _time, _columns


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class AtomcoreInstrumentTests(unittest.TestCase):
    def test_tabletop_retains_sections_and_needle_outputs_across_the_clip(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("Pillow is optional")

        sequence = json.loads((EXAMPLES / "tabletop.sequence.json").read_text())
        sequence["visualRig"] = json.loads((EXAMPLES / "tabletop.rig.json").read_text())
        trace = RenderTrace(start_frame=0, stop_frame=sequence["outputFrames"], focus=None)
        replay(sequence, trace=trace)
        board = Board(trace, "atomcore", "Tabletop Percussion")
        board.instruments = instrument_groups(sequence, trace)
        helpers = (font, _scope, _meter, board._spectrum, _tube, _gain, _slice, _time, _columns)
        expected = {"Exciter": 5, "Envelope": 5, "Tone Filter": 3}
        first = None
        for fraction in (0, .24, .49, .5, .76, .99):
            start = round((trace.stop_frame-800)*fraction)
            with self.subTest(fraction=fraction), \
                 patch("submediant.analog_face.paint_face_analog") as dial, \
                 patch("submediant.analog_face.paint_analog_meter") as meter, \
                 patch("submediant.crt.paint_crt_monitor") as master:
                draw_instrument_rig(board, start, start+800, helpers)
                panels = {role: [call.args[1] for call in dial.call_args_list
                                 if call.kwargs.get("label") == role] for role in expected}
                self.assertEqual({role: len(boxes) for role, boxes in panels.items()}, expected)
                if first is None:
                    first = panels
                self.assertEqual(panels, first)
                # Five source channels, two bus mixers and four master channel needles.
                self.assertGreaterEqual(meter.call_count, 11)
                master.assert_called_once()

    def test_seven_channel_rack_has_vertical_room_for_four_control_sections(self):
        from submediant.instrument_rig import ATOMCORE_KIT_BOX, atomcore_section_grid

        x,y,w,h = ATOMCORE_KIT_BOX
        # Same insets as the seven-channel Zigzag Fill face with a boundary port.
        zones = atomcore_section_grid(("exciter", "shape", "tone", "mix"),
                                     (x+24,y+59,(w-37)//7-10,h-84-25))
        self.assertEqual([stage for stage,_ in zones], ["exciter","shape","tone","mix"])
        self.assertTrue(all(rect[3] >= 21 for _,rect in zones))
