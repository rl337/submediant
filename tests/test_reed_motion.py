"""Challenge reed observations via the acceptance composition root."""
from dataclasses import replace
import unittest

import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.reed import spectrum
from submediant.reed_motion import ContactImpulse, ProgressiveLay, ReedDrive, ReedResonator
from submediant.wind_acoustics import BoreSolver, Cylinder, SidePort, SplitPort


class PointLay(ProgressiveLay):
    def gap(self, drop):
        return max(0., 1.-min(drop, (drop+.85)/2))


class PointConfig(AcceptanceConfig):
    def get_progressive_lay_class(self): return PointLay


class SealedReed(ReedResonator):
    def flow(self, drive, drop):
        return super().flow(replace(drive, bypass=0.), drop)


class SealedConfig(AcceptanceConfig):
    def get_reed_resonator_class(self): return SealedReed


class MissedContact(ContactImpulse):
    def integrate(self, excess, duration, slope_bound, cells, subdivisions):
        return super().integrate(excess, duration, 0., cells, subdivisions)


class MissedConfig(AcceptanceConfig):
    def get_contact_impulse_class(self): return MissedContact


class FixedTap(BoreSolver):
    def matched_branch(self, incident_pa, distance_m, rate_hz, area_ratio, speed_m_s):
        return super().matched_branch(incident_pa, .1, rate_hz, area_ratio, speed_m_s)


class TapConfig(AcceptanceConfig):
    def get_bore_solver_class(self): return FixedTap


class DisconnectedFlow(BoreSolver):
    def matched_branch(self, incident_pa, distance_m, rate_hz, area_ratio, speed_m_s):
        pressure, flow = super().matched_branch(incident_pa, distance_m, rate_hz, area_ratio, speed_m_s)
        if not area_ratio:
            flow[0] = -20.
        return pressure, flow


class FlowConfig(AcceptanceConfig):
    def get_bore_solver_class(self): return DisconnectedFlow


class BinaryBore(BoreSolver):
    def impedance(self, sections, hz, load_pa_s_m3):
        rounded = [replace(s, port=SidePort(s.port.chimney, s.port.fraction >= .5))
                   if isinstance(s.port, SplitPort) else s for s in sections]
        return super().impedance(rounded, hz, load_pa_s_m3)


class BinaryConfig(AcceptanceConfig):
    def get_bore_solver_class(self): return BinaryBore


class ReedMotionTests(unittest.TestCase):
    def test_harmonic_meter(self):
        t = np.arange(12*128)*np.pi/64
        state, power = spectrum(np.cos(t)+.1*np.cos(7*t), 128)
        self.assertEqual(state, "active")
        self.assertAlmostEqual(power, -20., places=4)
        self.assertEqual(spectrum(np.cos(2*t), 128), ("squeal", None))
        self.assertEqual(spectrum(.01*np.cos(t), 128), ("silent", None))

    def test_invalid_geometry(self):
        for f in (-1., 0., 1., float("nan")):
            with self.assertRaises(ValueError):
                SplitPort(Cylinder(.1, .01), f)
        with self.assertRaises(ValueError):
            ReedDrive(22., .4, .01, -.1)

    def test_adverse_substitutions(self):
        stories = {story.id: story for story in read_stories()}
        for config, story, metric in (
            (PointConfig, "taloneth_reed_response", "improved"),
            (PointConfig, "taloneth_reed_resolution", "worst_db"),
            (PointConfig, "taloneth_reed_stop", "gap_error"),
            (SealedConfig, "taloneth_reed_stop", "bypass_error"),
            (MissedConfig, "taloneth_reed_impulse", "relative_error"),
            (FlowConfig, "taloneth_vent_return", "spurious"),
            (TapConfig, "taloneth_vent_return", "timing_error"),
            (BinaryConfig, "taloneth_reed_vent", "relative_error"),
        ):
            with self.subTest(config=config, story=story):
                with self.assertRaisesRegex(AssertionError, "expected "+metric):
                    new_runner(config).run(stories[story])


class MovingReedTests(unittest.TestCase):
    def test_impact_and_sampling_domain(self):
        from pyiv import get_injector
        from submediant.reed_motion import BladeContact, ReedInlet, TonguedReed

        injector = get_injector(AcceptanceConfig())
        contact = injector.inject(BladeContact)
        player = injector.inject(TonguedReed)
        with self.assertRaises(ValueError):
            contact.collide(1e-5, 2000., 1., 1., 1e-6)
        with self.assertRaises(ValueError):
            contact.collide(1e-5, 2000., .6, .4, .001)
        inlet = ReedInlet(ReedDrive(22., .4, .01, 0.), 8., .2, 0., .08)
        with self.assertRaises(ValueError):
            player.respond(inlet, [.4]*10, 16, 0)
        with self.assertRaises(ValueError):
            player.respond(inlet, [.4]*10, 128, -1)
        with self.assertRaises(ValueError):
            player.respond(inlet, [.4]*10, 128, 0, [1.])
        flat = player.respond(inlet, [.4]*10, 128, 2)
        muted = player.respond(inlet, [.4]*10, 128, 2, [0.]*10)
        np.testing.assert_array_equal(muted.pressure, flat.pressure)
        self.assertGreater(np.max(abs(flat.output)), 0.)
        self.assertEqual(np.max(abs(muted.output)), 0.)

    def test_moving_reed_substitutions(self):
        from submediant.reed_motion import BladeContact, TonguedReed
        from submediant.wind_excitation import WindMode

        class WrongMass(BladeContact):
            def collide(self, mass, *args):
                return super().collide(2*mass, *args)

        class WrongDrive(TonguedReed):
            def respond(self, inlet, mouth, resolution, release, gain=None):
                result = super().respond(replace(inlet, swept=0.), mouth, resolution, release, gain)
                if gain is not None:
                    result.gap[:] *= gain
                return result

        class WrongLoss(WindMode):
            def traces(self, fractions, seed, rate, frames, hz, loss, coupling):
                return super().traces(fractions, seed, rate, frames, hz, loss+1., coupling)

        class Broken(AcceptanceConfig):
            def get_blade_contact_class(self): return WrongMass
            def get_tongued_reed_class(self): return WrongDrive
            def get_wind_mode_class(self): return WrongLoss

        stories = {s.id: s for s in read_stories()}
        for stage in ('blade_impact', 'tongue_release', 'inward_stability', 'reed_wander'):
            with self.subTest(stage=stage), self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Broken).run(stories['taloneth_'+stage])
