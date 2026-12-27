import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.cymbal_motion import (AnnularContact, CymbalMotionConfig, NormalImpact,
                                       PressureDecay, RadialGrip, RimSeat)
from submediant.felt_contact import FeltLaw


class CymbalTests(unittest.TestCase):
    def test_thresholds_and_domains(self):
        services = get_injector(CymbalMotionConfig())
        choke = services.inject(PressureDecay)
        np.testing.assert_array_equal(choke.envelopes([0., .3]), np.ones((2, 2)))
        np.testing.assert_allclose(choke.envelopes([.7]), [[.9968, .99616]])
        with self.assertRaises(ValueError):
            choke.envelopes([1.01])
        with self.assertRaises(ValueError):
            services.inject(RadialGrip).response(.9, .2, [2.], [.5], 40., 48000)
        with self.assertRaises(ValueError):
            services.inject(AnnularContact).sweep(RimSeat(1., 1., .001), [0], [1], [], 8)
        with self.assertRaisesRegex(ValueError, 'No separation'):
            services.inject(NormalImpact).resolve(FeltLaw(.01, 1e9, 2.5), .1, 48000, 1)

    def test_stories_reject_substitutions(self):
        class Fixed(RadialGrip):
            def response(self, radius, half_width, losses_per_s, grip_radius, pressure_loss_per_s, rate_hz):
                return super().response(radius, half_width, losses_per_s,
                                        np.full_like(grip_radius, .33), pressure_loss_per_s, rate_hz)

        class Dry(AnnularContact):
            def sweep(self, seat, *args):
                return super().sweep(replace(seat, squeeze_ns_m=0.), *args)

        class Soft(NormalImpact):
            def resolve(self, law, *args):
                return super().resolve(replace(law, stiffness=law.stiffness/2), *args)

        class Shared(PressureDecay):
            def envelopes(self, pressure):
                return super().envelopes(pressure)[:, [0, 0]]

        class Broken(AcceptanceConfig):
            def get_radial_grip_class(self): return Fixed
            def get_annular_contact_class(self): return Dry
            def get_normal_impact_class(self): return Soft
            def get_pressure_decay_class(self): return Shared

        stories = {s.id: s for s in read_stories()}
        for key in ('moving_grip', 'seat_arc', 'impact_clock', 'crash_pressure'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
