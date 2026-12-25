"""Historical experiments remain traceable without installing a study CLI."""
from pathlib import Path
import re
import unittest

from submediant.luthier_cli import discover_commands


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/requirements/stories/luthier2-experiments.md"


class ExperimentArchiveTests(unittest.TestCase):
    def test_retired_stories_have_evidence_and_pinned_sources(self):
        seen = set()
        commands = discover_commands()
        stories = ARCHIVE.read_text(encoding="utf-8").split("\n## ")[2:]
        self.assertTrue(stories)
        for story in stories:
            with self.subTest(title=story.splitlines()[0]):
                [key] = re.findall(r"\*\*Story\*\* `(\w+)`", story)
                self.assertNotIn(key, seen)
                seen.add(key)
                [record] = re.findall(r"\[Protocol and evidence\]\(([^)#]+)", story)
                self.assertTrue((ARCHIVE.parent / record).is_file(), record)
                sources = re.findall(r"/blob/[0-9a-f]{40}/([^)]+)", story)
                self.assertEqual(len(sources), 2)
                self.assertEqual(sources[0], sources[1])
                [replay] = re.findall(r"\[Replay `([^`]+)`", story)
                if "/luthier_commands/" in sources[1]:
                    self.assertNotIn(replay.split()[0], commands)


if __name__ == "__main__":
    unittest.main()
