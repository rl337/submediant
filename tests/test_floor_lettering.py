"""External markings look like writing, not a UI font over the gear."""
import unittest

from submediant.chalk import chalk_label, tape_label


class FloorLetteringTests(unittest.TestCase):
    def test_label_medium_is_deterministic_and_stays_at_its_anchor(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow is optional")

        def render(label):
            im = Image.new("RGB", (280, 60))
            label(ImageDraw.Draw(im), (20, 12), "Room return")
            return im

        chalk, tape = [render(label) for label in (chalk_label, tape_label)]
        self.assertEqual(render(chalk_label).tobytes(), chalk.tobytes())
        self.assertEqual(render(tape_label).tobytes(), tape.tobytes())
        self.assertNotEqual(chalk.tobytes(), tape.tobytes())
        self.assertGreater(chalk.getbbox()[0], tape.getbbox()[0])
        self.assertLess(chalk.getbbox()[2], tape.getbbox()[2])
        self.assertNotIn((221, 204, 160), [c for _, c in chalk.getcolors(256)])
        self.assertIn((221, 204, 160), [c for _, c in tape.getcolors(256)])

    def test_wide_meter_never_draws_above_its_bezel(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow is optional")
        from submediant.analog_face import paint_analog_meter
        im = Image.new("RGB", (220, 95))
        from submediant.legacy_chart_artwork import Drawing
        from submediant.equipment_pack_artwork import EquipmentPackArtwork
        from submediant.skin_model import ATOMCORE
        paint_analog_meter(Drawing(im,EquipmentPackArtwork(),ATOMCORE), (15, 35, 180, 38), .50)
        x,y,r,b=im.getbbox()
        self.assertTrue(15<=x<r<=195 and 35<=y<b<=73)
