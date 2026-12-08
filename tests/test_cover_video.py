"""Cover art is optional visualization input, not part of the sequence audio."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from submediant.cli import main
from submediant.visual import load_cover
from test_audio_trace import sequence_fixture


class CoverVideoTests(unittest.TestCase):
    def test_cli_explicit_and_adjacent_cover_only_in_instruments(self):
        with tempfile.TemporaryDirectory() as directory:
            seq = Path(directory) / "test-tune.sequence.json"
            fixture,_=sequence_fixture()
            seq.write_text(json.dumps(fixture))
            adjacent = seq.with_name("cover.png")
            adjacent.touch()
            output = seq.with_name("video.mp4")
            with patch("submediant.visual.render_video") as render:
                self.assertEqual(main(["video", str(seq), str(output)]), 0)
                self.assertEqual(render.call_args.kwargs["cover"], adjacent)
                self.assertEqual(render.call_args.kwargs["title"], "Test Tune")
                self.assertEqual(render.call_args.args[0], fixture)
                self.assertEqual(main(["video", str(seq), str(output), "--view", "circuit"]), 0)
                self.assertIsNone(render.call_args.kwargs["cover"])
                own = seq.with_name("a-different-cover.png")
                self.assertEqual(main(["video", str(seq), str(output), "--cover", str(own)]), 0)
                self.assertEqual(render.call_args.kwargs["cover"], own)
                with patch("submediant.cli.replay", return_value=b"sample"):
                    self.assertEqual(main(["audio", str(seq), str(output)]), 0)
                self.assertEqual(output.read_bytes(), b"sample")
                self.assertEqual(render.call_count, 3)

    def test_load_cover_keeps_image_and_rejects_non_square(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is optional")
        with tempfile.TemporaryDirectory() as directory:
            cover = Path(directory) / "cover.png"
            Image.new("RGB", (32, 32), (45, 116, 161)).save(cover)
            self.assertEqual(load_cover(cover).getpixel((16, 16)), (45, 116, 161))
            Image.new("RGB", (40, 32)).save(cover)
            with self.assertRaisesRegex(ValueError, "square"):
                load_cover(cover)

    def test_jewel_case_keeps_the_original_art_and_has_masking_tape_without_it(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is optional")
        from submediant.jewel_case import ART_BOX, COVER_STAGE_SIZE, paint_jewel_case

        x,y,w,h = ART_BOX
        before = Image.new("RGB", COVER_STAGE_SIZE, "#252525")
        art = Image.new("RGB", (w,h), "#2188ae")
        photographed = before.copy()
        paint_jewel_case(photographed, art, title="A different title", angle=0)
        self.assertEqual(photographed.crop((x,y,x+w,y+h)).tobytes(), art.tobytes())
        labelled = before.copy()
        paint_jewel_case(labelled, None, title="Long title for the currently playing sequence", angle=0)
        other = before.copy()
        paint_jewel_case(other, None, title="Another sequence", angle=0)
        self.assertNotEqual(labelled.tobytes(), other.tobytes())
        self.assertIn((221,204,160), [c for _,c in labelled.getcolors(4096)])
        self.assertEqual(labelled.crop((0,0,1280,720)).tobytes(),
                         before.crop((0,0,1280,720)).tobytes())


    def test_empty_well_and_tilt(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is optional")
        from submediant.jewel_case import ART_BOX, COVER_STAGE_SIZE, jewel_case_angle, paint_jewel_case

        x, y, w, h = ART_BOX
        cx, cy = x + w//2, y + h//2
        flat = Image.new("RGB", COVER_STAGE_SIZE, "#252525")
        paint_jewel_case(flat, title="Zigzag Fill", angle=0)
        self.assertEqual(flat.getpixel((cx,cy)), (23,30,30))  # Center spindle recess.
        self.assertNotEqual(flat.getpixel((cx,cy+115)), flat.getpixel((cx,cy+119)))
        posed = Image.new("RGB", COVER_STAGE_SIZE, "#252525")
        paint_jewel_case(posed, title="Zigzag Fill")
        self.assertNotEqual(posed.tobytes(), flat.tobytes())
        self.assertEqual(posed.crop((0,0,1280,720)).tobytes(),
                         flat.crop((0,0,1280,720)).tobytes())
        angles = [jewel_case_angle(str(i)) for i in range(20)]
        self.assertTrue(min(angles) < 0 < max(angles))
