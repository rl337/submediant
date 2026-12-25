"""Standalone acoustic providers, replaceable without global settings."""
import unittest

import numpy as np
from pyiv import get_injector

from submediant.wind_acoustics import AirProperties
from submediant.luthier_acoustic_models import (
    AcousticModelConfig, BowProbe, MembraneProjection, PipeBoundary, SplitBow,
    StationaryEnvelope, SurfaceMark, SurfaceTravel)


class AcousticModelTests(unittest.TestCase):
    def test_split_string_arrivals_and_independent_state(self):
        bow = get_injector(AcousticModelConfig()).inject(SplitBow)
        event = BowProbe(32)
        wave = bow.render(event)
        np.testing.assert_array_equal(wave[:12],0.)
        self.assertAlmostEqual(wave[12],.049347555062992245)
        self.assertGreater(np.linalg.norm(wave-bow.render(BowProbe(96))),.01)
        np.testing.assert_array_equal(wave[:500],bow.render(event,500))
        for invalid in (0,129,False):
            with self.assertRaises(ValueError):
                BowProbe(invalid)
        with self.assertRaisesRegex(ValueError,'Unsupported split delay'):
            bow.render(BowProbe(32,frequency_hz=241))

    def test_pipe_pressure_release_and_dimensionless_scaling(self):
        class SlowerAir(AcousticModelConfig):
            def get_air_properties(self):
                return AirProperties(speed_m_s=172.)

        boundary = get_injector(AcousticModelConfig()).inject(PipeBoundary)
        slower = get_injector(SlowerAir()).inject(PipeBoundary)
        self.assertEqual(boundary.reflection('NONE',1000),-1)
        self.assertEqual(boundary.reflection('PIPE',0),-1)
        self.assertAlmostEqual(boundary.reflection('PIPE',1000),
                               -.9612280935000311+.20922478212256299j)
        for mode in ('PIPE','BUFFLE'):
            reflection = boundary.reflection(mode,500,radius_m=.02)
            self.assertAlmostEqual(reflection,boundary.reflection(mode,1000))
            self.assertAlmostEqual(reflection,slower.reflection(mode,500))
            self.assertLess(abs(reflection),1)
        with self.assertRaisesRegex(ValueError,'Unknown'):
            boundary.reflection('open',250)

    def test_observation_override_is_local(self):
        class Bypass(StationaryEnvelope):
            def estimate(self, ratio_db):
                return ratio_db.copy()

        class Unfiltered(AcousticModelConfig):
            def get_stationary_envelope_class(self):
                return Bypass

        bins = np.full(100,6.)
        bins[30] += 12
        original = bins.copy()
        bypass = get_injector(Unfiltered()).inject(StationaryEnvelope)
        np.testing.assert_array_equal(bypass.estimate(bins),original)
        smoother = get_injector(AcousticModelConfig()).inject(StationaryEnvelope)
        np.testing.assert_allclose(smoother.estimate(bins),6.,atol=1e-12)
        np.testing.assert_array_equal(bins,original)
        with self.assertRaisesRegex(ValueError,'finite'):
            smoother.estimate([np.nan])

    def test_head_domain_and_rim_node(self):
        model = get_injector(AcousticModelConfig()).inject(MembraneProjection)
        point = dict(distance=1., angle_rad=.2, radius=0., angular_order=2, radial_count=3)
        np.testing.assert_allclose(model.project(**point), np.zeros((3, 2)), atol=1e-13)
        for changes in (dict(radius=.01), dict(distance=-.1), dict(angle_rad=np.nan),
                        dict(radial_count=0), dict(angular_order=-1)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                model.project(**(point | changes))

    def test_marks_at_block_edges_and_negative_coordinates(self):
        travel = get_injector(AcousticModelConfig()).inject(SurfaceTravel)
        mark = SurfaceMark(5, 2)
        self.assertEqual(list(travel.crossings(mark, -3, 7)), [2, 7])
        self.assertEqual(list(travel.crossings(mark, 7, 7)), [])
        self.assertEqual(list(travel.crossings(mark, 7, -3)), [2, -3])
        for args in ((0, 0), (5, 5), (5, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                SurfaceMark(*args)
