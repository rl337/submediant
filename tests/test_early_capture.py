"""Rolling the chord must not restore the original room-selection error."""
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_equipment import PerformanceRoom
from submediant.luthier_room import GroupedRoom


class EarlyCaptureTests(unittest.TestCase):
    def test_counting_rolled_notes_as_independent_beats_is_detected(self):
        class Ungrouped(GroupedRoom):
            def resolve(self, scene, notes, lively):
                return PerformanceRoom.resolve(self, scene, notes, lively)

        class Broken(AcceptanceConfig):
            def get_grouped_room_class(self): return Ungrouped

        story = next(s for s in read_stories() if s.id == "pete_early_cardioids")
        with self.assertRaisesRegex(AssertionError, "distinct"):
            new_runner(Broken).run(story)
