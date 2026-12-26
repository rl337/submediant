"""Substitute broken contact laws while leaving the score and references intact."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.cedar_native import ExpressiveCedarBank
from submediant.pluck_motion import CourseContact, FingerMotion, FretMotion, FretSegment, PickMotion


class FixedFraction(PickMotion):
    def position(self, distance_m, length_m):
        return .125


class FreshPick(PickMotion):
    def sweep(self, contacts, *args):
        solve = super().sweep
        return tuple(solve((c,), *args)[0] for c in contacts)


class PitchOnly(FretMotion):
    def trace(self, segments, *args):
        return super().trace(tuple(replace(s, moving=True) for s in segments), *args)


class NoLoss(FretMotion):
    def trace(self, *args):
        trace = super().trace(*args)
        return replace(trace, integral_s=(0.,)*len(trace.command))


class NoMute(FingerMotion):
    def release(self, mass, frequencies, frames, initial, position, impulse, release, mute, *args):
        return super().release(mass, frequencies, frames, initial, position, impulse, release, 0., *args)


class FixedTension(FingerMotion):
    def excursion(self, *args):
        return 0.


class PluckTests(unittest.TestCase):
    def test_substitutions(self):
        stories = {s.id: s for s in read_stories()}
        for name, pick, fret, finger, failure in (
                ("pick_path", FixedFraction, FretMotion, FingerMotion, "saddle_gain_m"),
                ("pick_memory", FreshPick, FretMotion, FingerMotion, "error_ns"),
                ("fret_travel", PickMotion, PitchOnly, FingerMotion, "consistent"),
                ("slide_loss", PickMotion, NoLoss, FingerMotion, "upper_db"),
                ("finger_work", PickMotion, FretMotion, NoMute, "energy_error_j"),
                ("string_stretch", PickMotion, FretMotion, FixedTension, "min_cents")):
            class Broken(AcceptanceConfig):
                def get_pick_motion_class(self): return pick
                def get_fret_motion_class(self): return fret
                def get_finger_motion_class(self): return finger

            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, "expected "+failure):
                new_runner(Broken).run(stories["taloneth_"+name])

    def test_altered_pitch_control_cannot_pass_as_a_motionless_bend(self):
        story = next(s for s in read_stories() if s.id == "taloneth_fret_travel")
        original = ExpressiveCedarBank.block_state
        for count, name in ((1, "root"), (2, "link-1"), (6, "link-3")):
            for endpoint in (-2, -1):
                def altered(bank, notes, frames):
                    state = original(bank, notes, frames)
                    if len(notes) == count:
                        _, pitches = state["expression"][name]["knots"]
                        pitches[endpoint] += .01
                    return state

                with self.subTest(note=name, endpoint=endpoint), patch.object(
                        ExpressiveCedarBank, "block_state", altered):
                    with self.assertRaisesRegex(AssertionError, "Changed Cedar pitch endpoints"):
                        new_runner().run(story)

    def test_reject_unresolved_or_overlapping_contacts(self):
        pick = PickMotion()
        contacts = (CourseContact(0, .648, 70.), CourseContact(23, .648, 72.))
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            pick.sweep(contacts, .2, 1., 24, 300., .9)
        with self.assertRaisesRegex(ValueError, "energy"):
            pick.displacement([0.], [1.], .0001)
        with self.assertRaisesRegex(ValueError, "trajectory"):
            FretSegment(2, 1., 4., True)

    def test_fret_command_decays_across_a_link_and_blocks(self):
        segments = (FretSegment(11, 0., 1., True), FretSegment(11, 1., 2., True))
        trace = FretMotion().trace(segments, 3, .001, 2)
        self.assertEqual(trace.crossings, (5, 16))
        self.assertEqual(trace.command[:5], (0.,)*5)
        self.assertGreater(trace.command[10], trace.command[11])
        self.assertGreater(trace.integral_s[11], trace.integral_s[10])
        self.assertLess(trace.gain(11, 2, 1.), trace.gain(11, 1, 1.))
