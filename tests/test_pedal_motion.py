"""Ensure schedules and measurements depend on the injected physical laws."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.pedal_motion import HandRecovery, Movement, PedalMotion


class NoTravel(PedalMotion):
    def close(self, *args, **kwargs):
        return replace(super().close(*args, **kwargs), contact_frame=0)


class NoPressure(PedalMotion):
    def close(self, rate, speed, grip, *args, **kwargs):
        return super().close(rate, speed, 0., *args, **kwargs)


class NoMemory(HandRecovery):
    def plan(self, *args, **kwargs):
        return super().plan(*args, **kwargs, dose_per_m=0.)


class RawSensor(PedalMotion):
    def transitions(self, rate, pressures):
        return super().transitions(rate, pressures, smoothing_s=1e-6, low=.499, high=.501)


class PedalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stories = {s.id: s for s in read_stories() if s.path.parent.name == "pedal"}

    def test_stories_detect_missing_mechanics(self):
        for name, motion, recovery in (
                ("plate_contact", NoTravel, HandRecovery),
                ("plate_pressure", NoPressure, HandRecovery),
                ("hand_recovery", PedalMotion, NoMemory),
                ("foot_sensor", RawSensor, HandRecovery)):
            class Broken(AcceptanceConfig):
                def get_pedal_motion_class(self): return motion
                def get_hand_recovery_class(self): return recovery

            story = self.stories["taloneth_"+name]
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, story.id + ".*expected "):
                new_runner(Broken).run(story)

    def test_missing_gap_between_extremes(self):
        class Invalid(PedalMotion):
            def close(self, rate, speed, grip, *args, **kwargs):
                r = super().close(rate, speed, grip, *args, **kwargs)
                return replace(r, gap_m=float("nan")) if grip == .6 else r

        class Broken(AcceptanceConfig):
            def get_pedal_motion_class(self): return Invalid

        with self.assertRaisesRegex(AssertionError, "Nonfinite pedal measurement"):
            new_runner(Broken).run(self.stories["taloneth_plate_pressure"])

    def test_reject_invalid_inputs(self):
        with self.assertRaises(ValueError):
            PedalMotion().close(24000, .25, float("nan"), 20, 500)
        with self.assertRaises(ValueError):
            list(PedalMotion().transitions(24000, [0., 1.1]))
        with self.assertRaises(ValueError):
            list(HandRecovery().plan([[Movement("R", 5, 10)], [Movement("R", 4, 10)]],
                                     24000, 2400, 480, 3000, 2.))
