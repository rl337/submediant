"""Profiles change the view, never the native sequence audio."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from submediant.cli import main
from submediant.sequence import replay

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class RigCLITests(unittest.TestCase):
    def test_rig_sidecar_is_passed_only_to_video(self):
        fixture = EXAMPLES / "tabletop.sequence.json"
        sidecar = EXAMPLES / "tabletop.rig.json"
        body = fixture.read_bytes()
        with patch("submediant.visual.render_video") as render:
            self.assertEqual(main(["video",str(fixture),"unused.mp4","--rig",str(sidecar)]),0)
        got = render.call_args.args[0]
        self.assertEqual(got["visualRig"], json.loads(sidecar.read_bytes()))
        self.assertEqual(fixture.read_bytes(), body)
        native = replay(json.loads(body))
        self.assertEqual(replay(got),native)
        self.assertEqual(hashlib.sha256(native).hexdigest(),got["expectedWavSha256"])

    def test_atomcore_selector_accepts_old_spelling(self):
        fixture = EXAMPLES / "tabletop.sequence.json"
        for name in ("atomcore", "vacuum-tube-core"):
            with self.subTest(name=name), patch("submediant.visual.render_video") as render:
                self.assertEqual(main(["video", str(fixture), "unused.mp4", "--skin", name]), 0)
                self.assertEqual(render.call_args.kwargs["skin"], "atomcore")
