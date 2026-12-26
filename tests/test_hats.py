"""Isolated two-rim contact, including adverse provider substitutions."""
from dataclasses import replace
import unittest

from pyiv import get_injector

from submediant.rim_contact import RimContact, RimContactConfig, RimPair
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner


class RimContactTests(unittest.TestCase):
    def test_free_flight_and_fresh_state(self):
        contact = get_injector(RimContactConfig()).inject(RimContact)
        pair = RimPair(.004, .04, .06, 8e6)
        flight = contact.motion(pair, .5, -.5, 96000, 200)
        closure = list(contact.motion(pair, .5, -.5, 96000, 1000))
        self.assertGreater(max(p.force_n for p in closure), 0.)
        self.assertEqual(list(flight), closure[:201])
        self.assertTrue(all(p.force_n == 0. and p.upper_m_s == .5 and p.lower_m_s == -.5
                            for p in closure[:201]))

    def test_reject_invalid_parameters(self):
        pair = RimPair(.004, .04, .06, 8e6)
        for field in ("gap_m", "upper_kg", "lower_kg", "stiffness"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                replace(pair, **{field: -1.})
        contact = get_injector(RimContactConfig()).inject(RimContact)
        for args in ((float("nan"), 0., 96000, 100), (.5, 0., 0, 100), (.5, 0., 96000, -1)):
            with self.assertRaises(ValueError):
                list(contact.motion(pair, *args))

    def test_moving_lower_rim_and_stiffness_are_observable(self):
        class Stationary(RimContact):
            def motion(self, pair, upper, lower, rate, frames):
                return super().motion(pair, upper, 0., rate, frames)

        class Softer(RimContact):
            def motion(self, pair, upper, lower, rate, frames):
                return super().motion(replace(pair, stiffness=pair.stiffness/2),
                                      upper, lower, rate, frames)

        class PhantomTransfer(RimContact):
            def motion(self, pair, upper, lower, rate, frames):
                for i, point in enumerate(super().motion(pair, upper, lower, rate, frames)):
                    if upper == .1 and i == 10:
                        yield replace(point, upper_m_s=upper-.003, lower_m_s=lower+.002)
                    else:
                        yield point

        class Frozen(RimContact):
            def motion(self, pair, upper, lower, rate, frames):
                for point in super().motion(pair, upper, lower, rate, frames):
                    yield replace(point, upper_m_s=upper, lower_m_s=lower)

        story = next(s for s in read_stories() if s.id == "taloneth_moving_rims")
        cases = ((Stationary, "step 4.*first_error_s"), (Softer, "duration_error_frames"),
                 (PhantomTransfer, "step 6.*transfer_error_ns"), (Frozen, "transfer_error_ns"))
        for provider, failure in cases:
            class Control(AcceptanceConfig):
                def get_rim_contact_class(self):
                    return provider

            with self.subTest(provider=provider), self.assertRaisesRegex(AssertionError, failure):
                new_runner(Control).run(story)
