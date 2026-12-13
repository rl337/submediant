"""Portable production data, camera orientation and wet-sand contact behavior."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import numpy as np
from scipy import signal

ROOT=Path(__file__).resolve().parents[1]
EXAMPLE=ROOT/'examples/foley/riverbed/render.py'
spec=importlib.util.spec_from_file_location('riverbed_foley_example',EXAMPLE)
example=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=example
spec.loader.exec_module(example)


class RiverbedFoleyExampleTests(unittest.TestCase):
    def test_distributed_inputs_cover_the_exact_production(self):
        score,camera,layout,cues,positions,provenance=example.inputs()
        self.assertEqual((len(layout),len(score['impacts']),len(score['groundRain']['events'])),(30,1094,5299))
        self.assertEqual(len(cues),6393)
        self.assertEqual(len(camera.times),5185)
        self.assertEqual(camera.times[-1],216)
        self.assertEqual(set(positions),set(layout))
        self.assertEqual(example.digest(EXAMPLE.parent/'data/composition.json'),provenance['originalCompositionSha256'])
        for oid,point in positions.items():
            self.assertTrue(np.isfinite(point).all(),oid)

    def test_changed_distributed_data_fails_before_rendering(self):
        with patch.object(example,'digest',return_value='changed'):
            with self.assertRaisesRegex(ValueError,'input changed'):
                example.inputs()

    def test_camera_orientation_rotation_distance_and_elevation(self):
        eyes=np.array([[0.,0.,1.]])
        targets=np.array([[0.,1.,1.]])
        left=example.spatial_gains(eyes,targets,[-2,2,1])[0]
        right=example.spatial_gains(eyes,targets,[2,2,1])[0]
        np.testing.assert_allclose(left,right[:,::-1])
        self.assertGreater(left[0,0],left[0,1])
        turned=example.spatial_gains(eyes,np.array([[1.,0.,1.]]),[0,2,1])[0]
        self.assertGreater(turned[0,0],turned[0,1])
        near=example.spatial_gains(eyes,targets,[0,2,1])[0]
        far=example.spatial_gains(eyes,targets,[0,5,1])[0]
        self.assertGreater(np.linalg.norm(near),np.linalg.norm(far))
        self.assertAlmostEqual(np.linalg.norm(example.spatial_gains(eyes,targets,[0,2.5,1])[0]),1.)
        tilted=example.spatial_gains(eyes,np.array([[0.,1.,3.]]),[2,2,1])[0]
        np.testing.assert_allclose(tilted,right)

    def test_subframe_camera_interpolation_and_vertical_guard(self):
        camera=example.CameraTrack([dict(eye=[i/24,0,1],target=[i/24,1,1]) for i in range(5185)])
        eye,target=camera.sample(np.array([1/48]))
        self.assertAlmostEqual(eye[0,0],1/48)
        self.assertAlmostEqual(target[0,0],1/48)
        with self.assertRaises(AssertionError):
            example.spatial_gains(np.array([[0.,0.,0.]]),np.array([[0.,0.,1.]]),[1,1,0])

    def test_rain_is_seeded_finite_and_muffled(self):
        score,*_=example.inputs()
        event=score['groundRain']['events'][0]
        first=example.rain_response(event)
        np.testing.assert_array_equal(first,example.rain_response(event))
        self.assertEqual(len(first),2040)
        self.assertEqual(first[0],0.)
        self.assertEqual(first[-1],0.)
        frequencies,power=signal.periodogram(first,24000)
        self.assertLess(power[frequencies>2500].sum()/power.sum(),.01)

    def test_output_cannot_overwrite_sources_or_prior_runs(self):
        for path in [str(ROOT),str(ROOT/'build'),str(EXAMPLE.parent)]:
            with self.subTest(path=path),self.assertRaises(ValueError):
                example.output_path(path)
        self.assertTrue(example.output_path(ROOT/'build/foley-unwritten-test-run').is_relative_to(ROOT/'build'))
