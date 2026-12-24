"""LUT-10 capture, comparison, refutation and evidence checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_hammer_study import HammerStudy
from submediant.luthier_hammer_trial import HammerTrial
from submediant.luthier_contact import HammerContact, ContactResolution


class HammerExperimentTests(unittest.TestCase):
    def test_capture_then_compare(self):
        with TemporaryDirectory() as directory:
            before = Path(directory)/'before.json'
            after = Path(directory)/'after.json'
            self.assertEqual(main(['hammer-study', '--output', str(before)]), 0)
            frozen = before.read_bytes()
            self.assertEqual(main(['hammer-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            self.assertEqual(before.read_bytes(), frozen)
            report = json.loads(after.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            self.assertEqual(len(report['cases']), 8)
            self.assertTrue(all(r['passed'] for r in report['cases']))

    def test_reject_incomplete_and_refute_unchanged(self):
        study = HammerStudy()
        trial = HammerTrial(study, HammerContact(ContactResolution()))
        evidence = study.baseline()
        with patch.object(trial.contact, 'force',
                   lambda hammer, hz, v: hammer.contact_force_newtons(hz, v, False)):
            self.assertEqual(trial.compare(json.dumps(evidence).encode())['verdict'], 'refuted')
        evidence['cases'].pop()
        with self.assertRaisesRegex(ValueError, 'Inconclusive'):
            trial.compare(json.dumps(evidence).encode())

    def test_injected_measurement(self):
        class Marker(HammerStudy):
            def baseline(self):
                return {'marker': True}

        class Config(LuthierConfig):
            def get_hammer_study_class(self):
                return Marker

        with TemporaryDirectory() as directory:
            path = Path(directory)/'override.json'
            self.assertEqual(main(['hammer-study', '--output', str(path)], config=Config()), 0)
            self.assertEqual(json.loads(path.read_bytes()), {'marker': True})
