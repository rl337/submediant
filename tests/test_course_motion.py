"""Check physical boundaries and reject plausible shortcuts in course stories."""
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.course_motion import (BridgeBank, BridgeMove, CourseMotionConfig, DiscContact,
                                     PairedPartial, SegmentMotion, SplitLength)
from submediant.harp_motion import HarpCourse


class CourseTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(CourseMotionConfig())

    def test_absent_disc(self):
        disc = self.services.inject(DiscContact)
        course = HarpCourse(1, 200., .002, False)
        work, force, _ = disc.release(course, 200., .001, 0., 2000., True, 100)
        self.assertEqual(work, 0.)
        self.assertEqual(max(abs(force)), 0.)

    def test_domains_and_identity(self):
        course = SplitLength(.6, .2, .002, 72.)
        self.assertEqual(course, course.pressed(0., 4000.))
        with self.assertRaises(ValueError):
            course.shortened(.6, move_bridge=True)
        with self.assertRaises(ValueError):
            self.services.inject(BridgeBank).delays((BridgeMove(.5, .7, 100., 12),), 12, 24000.)
        with self.assertRaises(ValueError):
            self.services.inject(PairedPartial).sum_at_release(100., 12000., 0, 20)

    def test_adverse_controls(self):
        class Absent(DiscContact):
            def release(self, course, target_hz, peak_m, clearance_m, spring_n_m, engaged, frames):
                return super().release(course, target_hz, peak_m, clearance_m, spring_n_m, False, frames)

        class Aligned(PairedPartial):
            def sum_at_release(self, first_hz, second_hz, offset, frames):
                return super().sum_at_release(first_hz, second_hz, 0, frames)

        class Weak(SegmentMotion):
            def energy(self, line, force_n, coupling_n_m):
                return super().energy(line, force_n, coupling_n_m/2)

        class Shared(BridgeBank):
            def delays(self, moves, frames, rate_hz):
                settings = super().delays(moves, frames, rate_hz)
                return np.repeat(settings[:1], len(settings), axis=0)

        class Wrong(AcceptanceConfig):
            def get_disc_contact_class(self): return Absent
            def get_paired_partial_class(self): return Aligned
            def get_segment_motion_class(self): return Weak
            def get_bridge_bank_class(self): return Shared

        stories = {s.id: s for s in read_stories()}
        for key in ('fork_disc', 'course_beat', 'afterlength', 'bridge_bank'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Wrong).run(story)
