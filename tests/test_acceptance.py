"""Harness regressions, independent of the historical archive integrity test."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from acceptance.catalog import GUIDE, Step, guide, read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.playback import PlaybackSessions
from acceptance.runner import matches
from submediant.equipment_studio import EquipmentStudioConfig


class AcceptanceTests(unittest.TestCase):
    def test_generated_guide_and_real_operations(self):
        stories = read_stories()
        self.assertEqual(GUIDE.read_text(encoding="utf-8"), guide(stories))
        runner = new_runner()
        for story in stories:
            with self.subTest(story=story.id):
                for step in story.steps:
                    runner.operation(step)

    def test_invalid_stages_do_not_disappear(self):
        row = json.loads(read_stories()[0].path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "suite"
            folder.mkdir()
            path = folder / "stage.json"
            for changes in ({"steps": []}, {"persona": "missing"}, {"archive": "missing"},
                            {"implementation": " "}, {"steps": [dict(row["steps"][0], expect={})]},
                            {"steps": [dict(row["steps"][0], expect={"x": {"approx": 0}})]}):
                with self.subTest(changes=changes):
                    path.write_text(json.dumps(row | changes), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        read_stories(Path(tmp))
            path.write_text(json.dumps(row), encoding="utf-8")
            (folder / "again.json").write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate story ID"):
                read_stories(Path(tmp))

    def test_fail_closed(self):
        runner = new_runner()
        with self.assertRaises(ValueError):
            runner.operation(Step("__init__", {}, {"x": {"eq": 0}}))
        for value, op, expected in [(1, "eq", True), (True, "gte", 1),
                                    (float("nan"), "eq", 0), (float("inf"), "gt", 1)]:
            self.assertFalse(matches(value, op, expected))

    def test_ignored_override_fails_with_identical_audio(self):
        class DefaultOnly(PlaybackSessions):
            def render(self, config, instrument, part, frames):
                return super().render(EquipmentStudioConfig, instrument, part, frames)

        class Control(AcceptanceConfig):
            def get_playback_sessions_class(self): return DefaultOnly

        story = next(s for s in read_stories() if s.id == "taloneth_ride_blocks")
        with self.assertRaisesRegex(AssertionError, "candidate_block_frames|distinct_renders"):
            new_runner(Control).run(replace(story, steps=story.steps[:1]))
