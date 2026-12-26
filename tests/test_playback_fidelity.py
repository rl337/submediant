"""Keep elapsed-time replay independent of current machine load and verify the measured paths."""
from dataclasses import replace
import unittest
import json
from pathlib import Path

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.fidelity import StudioBench, totals


class DefaultReduction(StudioBench):
    def capture(self, kind, pitch, velocity, value, count, decoded):
        return super().capture(kind, pitch, velocity, value, None, decoded)


class WrongDefinition(StudioBench):
    def capture(self, *args):
        row, elapsed = super().capture(*args)
        if args[-1]:
            row = replace(row, definition=replace(row.definition, label="Different preset"))
        return row, elapsed


class FrozenClock(StudioBench):
    def now(self):
        return 1


class PlaybackFidelityTests(unittest.TestCase):
    def test_complete_matrix(self):
        path = Path(__file__).parent / "fixtures/playback/session-times.json"
        recorded = json.loads(path.read_text(encoding="utf-8"))["rows"]
        steps = [step for story in read_stories() for step in story.steps if step.verb == "compare_sessions"]
        self.assertEqual(len(recorded), 14)
        self.assertCountEqual([json.dumps(r["args"], sort_keys=True) for r in recorded],
                              [json.dumps(dict(s.arguments), sort_keys=True) for s in steps])

    def test_invalid_timing_rows(self):
        settings = [[dict(build_ns=5, render_ns=9), dict(build_ns=1, render_ns=2)]]*2
        self.assertEqual(totals(settings, 2), [14, 3, 14, 3])
        with self.assertRaises(ValueError):
            totals(settings, 3)
        for changes in (dict(build_ns=0), dict(render_ns=-1), dict(total_ns=12)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                totals([[dict(build_ns=5, render_ns=9) | changes]]*2, 1)

    def test_rejected_substitutions(self):
        stories = {s.id: s for s in read_stories()}
        for cls, slug, reason in ((DefaultReduction, "kernel_precision", "Unobserved reduction"),
                                  (WrongDefinition, "kick_definition", "expected same_replay"),
                                  (FrozenClock, "cedar_latency", "Invalid playback clock")):
            class Broken(AcceptanceConfig):
                def get_studio_bench_class(self): return cls

            with self.subTest(slug=slug), self.assertRaisesRegex(AssertionError, reason):
                new_runner(Broken).run(stories["taloneth_"+slug])
