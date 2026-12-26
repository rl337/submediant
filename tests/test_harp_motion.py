"""A phase reversal can preserve pitch and energy during a harp gesture."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.harp_motion import HarpMotion


class HarpTests(unittest.TestCase):
    def test_reversal_and_absent_discs(self):
        class Inverted(HarpMotion):
            def trajectory(self, course, *args, **options):
                trace, work = super().trajectory(course, *args, **options)
                if work:
                    trace[options["start"]+1:] *= -1
                return trace, work

        class AllDiscs(HarpMotion):
            def trajectory(self, course, *args, **options):
                return super().trajectory(replace(course, discs=True), *args, **options)

        stage = next(s for s in read_stories() if s.id == "taloneth_pedal_retuning")
        for provider, field in ((Inverted, "state_error"), (AllDiscs, "unchanged")):
            class Broken(AcceptanceConfig):
                def get_harp_motion_class(self): return provider

            with self.subTest(field=field), self.assertRaisesRegex(AssertionError, field):
                new_runner(Broken).run(stage)
