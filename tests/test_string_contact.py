"""Protect the discrimination offered by the string contact stories."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.string_contact import FrettingHand, PartialContact, StringMode


class UniformContact(PartialContact):
    def land(self, mode, x_m, v_m_s, harmonic, position, resistance_ns_m, rate, steps):
        return super().land(mode, x_m, v_m_s, harmonic, .25, resistance_ns_m, rate, steps)


class FixedTimer(PartialContact):
    def pick(self, mode, speed_m_s, spring_n_m, extension_m, coupled, rate, steps):
        return super().pick(mode, speed_m_s, spring_n_m, extension_m, False, rate, steps)


class UnlimitedReach(FrettingHand):
    def measure(self, gates, contacts, limits, block):
        return super().measure(gates, contacts, replace(limits, span_m=1.), block)


class StringContactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stories = {s.id: s for s in read_stories() if s.path.parent.name == "landing"}

    def test_node_rejects_uniform_damping(self):
        class Uniform(AcceptanceConfig):
            def get_partial_contact_class(self): return UniformContact

        with self.assertRaisesRegex(AssertionError, "expected node_change"):
            new_runner(Uniform).run(self.stories["taloneth_finger_landing"])

    def test_pick_rejects_prescribed_timer(self):
        class Prescribed(AcceptanceConfig):
            def get_partial_contact_class(self): return FixedTimer

        with self.assertRaisesRegex(AssertionError, "expected time_error"):
            new_runner(Prescribed).run(self.stories["taloneth_pick_release"])

    def test_hand_rejects_ignored_span(self):
        class LongReach(AcceptanceConfig):
            def get_fretting_hand_class(self): return UnlimitedReach

        with self.assertRaisesRegex(AssertionError, "expected conflicts"):
            new_runner(LongReach).run(self.stories["taloneth_fretting_hand"])

    def test_truncated_pull_does_not_report_release(self):
        with self.assertRaisesRegex(ValueError, "did not release"):
            PartialContact().pick(StringMode(.002, 165., 3.), .3, 300., .00025, True, 96000, 1)
