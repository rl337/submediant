"""Check the motion boundaries and the substitutions used to challenge stroke stories."""
from dataclasses import replace
import unittest
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.stick_motion import (Shaft, StickContacts, StickGeometry, StickMotionConfig,
                                     Stroke, Tip, TipFlight)


class StickTests(unittest.TestCase):
    def setUp(self):
        self.injector = get_injector(StickMotionConfig())
        self.tip = Tip(.04, .6, 24., 0.)

    def test_strict_cutoff_and_overlap(self):
        contacts = self.injector.inject(StickContacts)
        for cutoff, expected in ((1200, [0]), (1201, [0, 1200]), (2520, [0, 1200, 1920, 2352])):
            stroke = Stroke("R", 0, 1., cutoff)
            hits = tuple(h for block in contacts.blocks(self.tip, (stroke,), 1200) for h in block)
            self.assertEqual([h.frame for h in hits], expected)
        self.assertEqual(list(contacts.intervals(hits, 480)), [(1200, 0), (720, 0), (432, 48)])
        with self.assertRaises(ValueError):
            list(contacts.intervals(hits[::-1], 480))

    def test_missed_endpoints_and_invalid_flights(self):
        geometry = self.injector.inject(StickGeometry)
        a = Shaft((0., 0.), (1., 0.), .1, .1, -.1)
        b = Shaft((2., -1.), (2., 1.), .1, 0., 0.)
        self.assertAlmostEqual(geometry.clearance(a, b), .8)
        self.assertEqual(geometry.rim_delay(.18, .5, .1, .0054, 2., -8).frame, -8)
        flight = self.injector.inject(TipFlight)
        for speed in (0., float("nan"), .0001, 25.):
            with self.subTest(speed=speed), self.assertRaises(ValueError):
                flight.solve(self.tip, speed)
        with self.assertRaises(ValueError):
            replace(self.tip, restitution=1.1)

    def test_substitutions_fail_their_own_claims(self):
        class Free(TipFlight):
            def solve(self, tip, speed):
                return super().solve(replace(tip, drag_per_s=0.), speed)

        class Flattened(StickGeometry):
            def clearance(self, first, second):
                return super().clearance(replace(first, start=0., end=0.),
                                         replace(second, start=0., end=0.))

            def rim_delay(self, *args):
                return replace(super().rim_delay(*args), stick_count=1)

        class EarlyRelease(StickContacts):
            def blocks(self, tip, strokes, width):
                for block in super().blocks(tip, strokes, width):
                    yield tuple(h for h in block if h.frame == strokes[h.source].frame)

        class Broken(AcceptanceConfig):
            def get_tip_flight_class(self): return Free
            def get_stick_geometry_class(self): return Flattened
            def get_stick_contacts_class(self): return EarlyRelease

        stories = {s.id: s for s in read_stories()}
        for name, metric in (("checked_tip", "frame_error"), ("shaft_clearance", "clearance_error"),
                             ("rim_arrival", "sticks"), ("tap_ancestry", "contacts")):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Broken).run(stories["taloneth_"+name])
