import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.drum_drive import DrumDriveConfig, HeadChamber, PedalImpact, PortWork, PulseResonator
from submediant.percussion_transfer import DrumMode, WireCoupling


class DriveTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(DrumDriveConfig())

    def test_pulse_and_clock(self):
        filter_ = self.services.inject(PulseResonator)
        with self.assertRaises(ValueError):
            filter_.render([1., 0.], 12000., .5, .02, 24000)
        np.testing.assert_array_equal(filter_.render(np.zeros(32), 160., .5, .02, 24000), 0.)
        drum = HeadChamber(DrumMode(.04, 65.), DrumMode(.04, 89.), .05, 1000., 30000.,
                           3000., .06, 6.)
        pedal = self.services.inject(PedalImpact)
        with self.assertRaises(ValueError):
            pedal.strike(drum, 1., 0., -.01, 0., 24000, 200)
        trace = pedal.strike(drum, 1., 0., 0., 0., 24000, 200)
        self.assertTrue(np.all(trace.pad_force_n >= 0))
        self.assertGreater(max(trace.pad_force_n), 0.)
        self.assertEqual(trace.front_m_s[0], 0.)

    def test_replacements(self):
        class Shifted(PulseResonator):
            def render(self, pulse, hz, quality, conductance, rate):
                return super().render(pulse, hz+5., quality, conductance, rate)

        class Sealed(PedalImpact):
            def strike(self, chamber, speed_m_s, rest_m, vent_m2, pillow_per_s, rate, frames):
                return super().strike(chamber, speed_m_s, rest_m, 0., pillow_per_s, rate, frames)

        class NoWires(WireCoupling):
            def solve(self, link, *args):
                return super().solve(replace(link, contact_n_m=0.), *args)

        class Short(PortWork):
            def strike(self, system, impulses_ns, duration_s, steps):
                return super().strike(system, impulses_ns, .001, steps)

        class Broken(AcceptanceConfig):
            def get_pulse_resonator_class(self): return Shifted
            def get_pedal_impact_class(self): return Sealed
            def get_wire_coupling_class(self): return NoWires
            def get_port_work_class(self): return Short

        stories = {s.id: s for s in read_stories()}
        for name in ('kick_filter', 'kick_glide', 'kick_hold', 'snare_tension', 'rim_budget'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
