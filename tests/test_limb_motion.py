"""Adverse substitutions for contact timing, pressure, clearance and torsion."""
from dataclasses import replace
import unittest

import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.limb_motion import (
    BarSection, ContactClock, ContactDamping, GripLimits, GripMotion, SectionMotion,
)


class LimbMotionTests(unittest.TestCase):
    def rejects(self, config, name, message):
        story = next(s for s in read_stories() if s.id == 'taloneth_'+name)
        with self.assertRaisesRegex(AssertionError, message):
            new_runner(config).run(story)

    def test_missing_travel_and_calibration(self):
        class Fixed(ContactClock):
            def reserve(self, demand, hold, recovery, offset, speed):
                return super().reserve(demand, hold, recovery, (0, 0, 0), speed)

            def predict(self, demand, clock, delays):
                return demand

        class Broken(AcceptanceConfig):
            def get_contact_clock_class(self): return Fixed

        self.rejects(Broken, 'foot_release', 'expected release_error')
        self.rejects(Broken, 'sticking_lag', 'expected lag_error')

    def test_hold_also_requires_acoustic_loss(self):
        class Dry(ContactDamping):
            def energies(self, drive, touch, frames, pressure, intrinsic, loss):
                return super().energies(drive, touch, frames, 0., intrinsic, loss)

        class Broken(AcceptanceConfig):
            def get_contact_damping_class(self): return Dry

        for name in ('head_pressure', 'touch_release'):
            self.rejects(Broken, name, 'expected energy_error')

    def test_unchecked_landing(self):
        class MissingTime(GripMotion):
            def land(self, *args):
                return replace(super().land(*args), ready_frames=float('nan'))

        class Crossed(GripMotion):
            def land(self, *args):
                return replace(super().land(*args), collision=False)

        for solver, metric in ((MissingTime, 'Invalid ready frame'), (Crossed, 'expected collisions')):
            class Broken(AcceptanceConfig):
                def get_grip_motion_class(self): return solver

            self.rejects(Broken, 'mallet_span', metric)

    def test_bending_alone(self):
        class Centered(SectionMotion):
            def velocity(self, section, strike, pickup, impulse, frames):
                return super().velocity(section, strike, 0., impulse, frames)

        class Broken(AcceptanceConfig):
            def get_section_motion_class(self): return Centered

        self.rejects(Broken, 'bar_twist', 'expected velocity_error')

    def test_invalid_geometry_and_projection(self):
        with self.assertRaises(ValueError):
            BarSection(.04, 0., 440., 1310.)
        with self.assertRaises(ValueError):
            GripLimits(160, 16, 2400, -800, 480, 480, 80.)
        with self.assertRaises(ValueError):
            ContactDamping().energies(np.ones(2), np.ones(1), 12, .5, 2., 20.)
