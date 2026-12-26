"""Independent checks of propagation and deliberate faults in the live stories."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bow_motion import BowContact, BowMotion, ReturningBow
from submediant.component_model import RATE


class BowMotionTests(unittest.TestCase):
    def test_stick_arrival_and_lift(self):
        bow = get_injector(AcceptanceConfig()).inject(ReturningBow)
        contact = BowContact(.4, .8, .31)
        trace = bow.trace(contact, 80, .1, [.1]*100, [1.]*20 + [0.]*80)
        self.assertAlmostEqual(trace.tangential_n[0], .08)
        np.testing.assert_array_equal(trace.bridge_n[:4], 0.)
        self.assertAlmostEqual(trace.bridge_n[4], .08)
        np.testing.assert_array_equal(trace.tangential_n[20:], 0.)
        self.assertGreater(np.max(np.abs(trace.bridge_n[24:])), 0.)
        with self.assertRaisesRegex(ValueError, 'grid-aligned'):
            bow.trace(contact, 80, .11, [.1], [1.])

    def test_speed_alone_explains_only_nine_cells(self):
        class ConstantSlip(ReturningBow):
            def trace(self, contact, period, bridge_fraction, speed_m_s, normal_n):
                trace = super().trace(contact, period, bridge_fraction, speed_m_s, normal_n)
                return replace(trace, relative_m_s=np.asarray(speed_m_s))

        class Broken(AcceptanceConfig):
            def get_returning_bow_class(self): return ConstantSlip

        stage = next(s for s in read_stories() if s.id == 'taloneth_sustained_slip')
        with self.assertRaisesRegex(AssertionError, r'agreement.*0\.375'):
            new_runner(Broken).run(stage)

    def test_forgotten_overrun_reused_finger_and_reset_string(self):
        class MissingHistory(BowMotion):
            def move(self, position, speed, hair, length):
                result = super().move(position, speed, hair, length)
                return replace(result, first_overrun=None) if result.scaled_mm <= hair*RATE else result

            def coordinate(self, **kwargs):
                schedule = super().coordinate(**kwargs)
                return replace(schedule, conflicts=()) if 'finger' in schedule.conflicts else schedule

            def advance(self, *args):
                return 0j

        class Broken(AcceptanceConfig):
            def get_bow_motion_class(self): return MissingHistory

        stages = {s.id: s for s in read_stories()}
        for name, metric in [('hair_travel', 'overrun'), ('hand_schedule', 'conflicts'),
                             ('bow_flight', 'state_error')]:
            with self.subTest(metric=metric), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Broken).run(stages['taloneth_' + name])
