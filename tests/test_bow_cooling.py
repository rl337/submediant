"""The torsion comparison must reject the implicit update on matched starting heat."""
import unittest

from acceptance.bow import BowSessions
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner


class CoolingTests(unittest.TestCase):
    def test_implicit_contact_cannot_claim_subframe_improvement(self):
        class Implicit(BowSessions):
            def contact(self, surface, exponential):
                return super().contact(surface, False)

        class Control(AcceptanceConfig):
            def get_bow_sessions_class(self): return Implicit

        story = next(s for s in read_stories() if s.id == "taloneth_twist_heat")
        with self.assertRaisesRegex(AssertionError, "Incorrect interpolated slip"):
            new_runner(Control).run(story)
