"""Analytic and lifecycle checks for the uncalibrated vessel study."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from pyiv import get_injector

from submediant.luthier_vessels import (
    HelmholtzCavity, OpenAirColumn, VesselMode, VesselStudyConfig,
    VesselStudyRenderer, VesselStudyOptions, vessel_catalog,
)


class VesselStudyTests(unittest.TestCase):
    def test_cavity_scaling_and_topology(self):
        cavity = HelmholtzCavity(.0005, .009, .05, .0135, .4)
        expected = 343 / (2*np.pi) * np.sqrt(np.pi*.009**2/(.0005*.0635))
        self.assertAlmostEqual(cavity.frequency_hz, expected)
        self.assertAlmostEqual(replace(cavity, air_volume_m3=.00025).frequency_hz,
                               expected*np.sqrt(2))
        self.assertAlmostEqual(replace(cavity, neck_length_m=.1135).frequency_hz,
                               expected/np.sqrt(2))
        column = OpenAirColumn(.11, .035, .6, .15)
        self.assertAlmostEqual(column.frequency_hz, 343/(4*(.11+.6*.035)))
        with self.assertRaises(ValueError):
            replace(cavity, air_volume_m3=0)

    def test_impulse_recurrence_matches_closed_form_and_retains_tail(self):
        renderer = get_injector(VesselStudyConfig()).inject(VesselStudyRenderer)
        mode = VesselMode(237, .4, .3)
        drive = np.zeros(240); drive[0] = 1
        actual = renderer.response((mode,), drive)
        age = np.arange(len(actual))/24000
        oracle = .3*np.exp(-np.log(1000)*age/.4)*np.sin(2*np.pi*237*age)
        np.testing.assert_allclose(actual, oracle, atol=1e-12)
        self.assertEqual(len(actual), len(drive)+round(.4*2*24000))
        self.assertLess(np.max(abs(actual[-240:])), 1e-6)
        self.assertTrue(np.isfinite(actual).all())

    def test_modes_and_budgets_fail_before_rendering(self):
        renderer = VesselStudyRenderer(VesselStudyOptions())
        for frequency in (0, 12000, float('nan')):
            with self.subTest(frequency=frequency), self.assertRaises(ValueError):
                VesselMode(frequency, .4, .2)
        with self.assertRaises(ValueError):
            renderer.response((VesselMode(200, .4, 1),), np.zeros(60*24000))
        with self.assertRaises(ValueError):
            renderer.response((VesselMode(200, .4, 1),), np.array([np.nan]))

    def test_concrete_bodies_keep_cavity_and_structure_separate(self):
        bodies = vessel_catalog()
        self.assertEqual(len(bodies), 6)
        self.assertEqual(len({b.id for b in bodies}), 6)
        self.assertIsInstance(bodies[-1].cavity, OpenAirColumn)
        self.assertEqual(bodies[-1].material, 'tinplate steel')
        self.assertTrue(all(b.evidence_url.startswith('https://') for b in bodies))
        self.assertEqual(len({round(b.cavity.frequency_hz) for b in bodies}), 6)

    def test_renderer_config_is_replaceable(self):
        class Alternate(VesselStudyRenderer):
            implementation_id = 'test.alternate'
        class Selected(VesselStudyConfig):
            def get_renderer_class(self): return Alternate
        renderer = get_injector(Selected()).inject(VesselStudyRenderer)
        self.assertIsInstance(renderer, Alternate)

    def test_registered_scene_replay_and_artifact_audit(self):
        from scripts.luthier_vessel_study import (
            ROOT, register, run, audit, protocol, restore, render_scene,
        )
        build = ROOT/'build'; build.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='vessel-tests-',dir=build) as temporary:
            folder = Path(temporary)/'study'
            register(folder,seconds=12,seed=7)
            p = protocol(folder)
            self.assertTrue(p['events'])
            report = run(folder)
            self.assertEqual(len(report['cavitySweeps']),15)
            self.assertGreater(report['sceneFrames'],12*24000)
            self.assertGreater(audit(folder)['filesVerified'],30)
            # Historical audits use the frozen archive, not the current checkout.
            with patch('scripts.luthier_vessel_study.environment',return_value={}):
                self.assertGreater(audit(folder)['filesVerified'],30)
            renderer = get_injector(VesselStudyConfig()).inject(VesselStudyRenderer)
            bodies = tuple(restore(v) for v in p['bodies'])
            with np.load(folder/'scene-float.npz') as saved:
                replay = render_scene(p,bodies,renderer)
                np.testing.assert_array_equal(saved['scene'],replay[5])
                np.testing.assert_array_equal(saved['scene'],saved['dry']+saved['cave'])
            with self.assertRaises(ValueError): run(folder)
            with self.assertRaises(ValueError): register(folder,seconds=12,seed=7)
            extra = folder/'unexpected.txt'; extra.write_text('unexpected')
            with self.assertRaisesRegex(ValueError,'inventory changed'): audit(folder)
            extra.unlink()
            report_path = folder/'report.json'
            report_bytes = report_path.read_bytes(); report_path.unlink()
            with self.assertRaisesRegex(ValueError,'inventory changed'): audit(folder)
            report_path.write_bytes(report_bytes)
            wav = folder/'audio/scene.wav'
            wav.write_bytes(wav.read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'Artifact changed'):
                audit(folder)

    def test_interrupted_run_has_no_completion_marker(self):
        from scripts.luthier_vessel_study import ROOT, register, run, audit
        (ROOT/'build').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='vessel-failure-',dir=ROOT/'build') as temporary:
            folder = Path(temporary)/'study'
            register(folder,seconds=12)
            with patch.object(VesselStudyRenderer,'response',side_effect=RuntimeError('interrupted')):
                with self.assertRaisesRegex(RuntimeError,'interrupted'): run(folder)
            self.assertFalse((folder/'complete.json').exists())
            with self.assertRaises(FileNotFoundError): audit(folder)
            with self.assertRaises(FileExistsError): run(folder)


if __name__ == '__main__':
    unittest.main()
