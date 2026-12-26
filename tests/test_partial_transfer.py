"""Challenge signed bridge coupling and the identity of a switch history."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.strings import StringSessions
from submediant.luthier_bridge import BridgeAssembler


class TransferTests(unittest.TestCase):
    def test_unsigned_receiver_fails(self):
        class Unsigned(BridgeAssembler):
            def partials(self, ports, body):
                return super().partials(tuple(replace(p, participation=abs(p.participation))
                                              for p in ports), body)

        class Broken(AcceptanceConfig):
            def get_bridge_assembler_class(self): return Unsigned

        story = next(s for s in read_stories() if s.id == "taloneth_signed_transfer")
        with self.assertRaisesRegex(AssertionError, "reversal"):
            new_runner(Broken).run(story)

    def test_wrong_endpoint_after_fade_fails(self):
        class WrongHistory(StringSessions):
            def bank(self, model, initial, change=None):
                bank = super().bank(model, initial, change)
                if change or not initial.tuning:
                    return bank

                class Tail:
                    def process(self, *args):
                        result = bank.process(*args)
                        result.outputs["out"][-1] += .0001
                        return result
                return Tail()

        class Broken(AcceptanceConfig):
            def get_string_sessions_class(self): return WrongHistory

        story = next(s for s in read_stories() if s.id == "taloneth_switch_phase_grid")
        with self.assertRaisesRegex(AssertionError, "same_hashes"):
            new_runner(Broken).run(story)
