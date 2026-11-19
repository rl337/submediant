import importlib.util
import unittest

from submediant.chalk import _painter_layout, painter_tape_label, tape_label


class PainterTapeTests(unittest.TestCase):
    def test_hand_placed_labels_lean_in_both_directions(self):
        def rise(text):
            _, border, ink, _, _ = _painter_layout(text, 14)
            self.assertGreater(len(border), 8, 'end strips have multiple tears')
            self.assertTrue(ink)
            return border[1][1]-border[0][1]
        self.assertGreater(rise('VOICES / SYNTH DEVICES'), 5)
        self.assertLess(rise('TABLETOP PERCUSSION'), -5)

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'requires optional Pillow')
    def test_blue_tape_and_black_marker_do_not_change_yellow_tape(self):
        from PIL import Image, ImageDraw
        import numpy as np
        im = Image.new('RGB',(270,120),'#343434')
        painter_tape_label(ImageDraw.Draw(im),(130,9),'TABLETOP PERCUSSION',anchor='mt')
        tape_label(ImageDraw.Draw(im),(130,71),'TABLETOP PERCUSSION',anchor='mt')
        blue = set(map(tuple,np.asarray(im.crop((0,0,270,57))).reshape(-1,3)))
        yellow = set(map(tuple,np.asarray(im.crop((0,57,270,120))).reshape(-1,3)))
        self.assertIn((82,138,202), blue)
        self.assertIn((21,23,26), blue)
        self.assertIn((221,204,160), yellow)
        self.assertNotIn((82,138,202), yellow)
