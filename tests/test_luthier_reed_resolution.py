"""RE02. Exercise actual injected contact laws and preserve every closure regime."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_reed_resolution_trial import ReedResolutionTrial
from submediant.luthier_reed_study import LinearContact


class ReedResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as root:
            path = Path(root)/'before.json'
            if main(['reed-resolution-study', '--output', str(path)]) != 0:
                raise RuntimeError('RE02 baseline failed')
            cls.evidence = path.read_bytes()

    def test_adaptive_impulses_static_bypass_and_pressure_sweeps(self):
        trial = get_injector(LuthierConfig()).inject(ReedResolutionTrial)
        report = trial.compare(self.evidence)
        self.assertEqual(report['baseline_sha256'], sha256(self.evidence).hexdigest())
        self.assertEqual(report['verdict'], 'verified')
        self.assertEqual(report['P71b']['verdict'], 'verified')
        pulses = report['P71b']['cases']
        self.assertEqual(sum(p['coarse']['impulse']==0 for p in pulses), 2)
        for pulse in pulses:
            self.assertLess(pulse['relative_error'], .002)
            self.assertGreater(pulse['evaluations_saved'], 0)
            self.assertAlmostEqual(pulse['adaptive']['impulse'], pulse['fine']['impulse'])
        self.assertEqual(report['P74b']['verdict'], 'verified')
        sealed, leaking = [p['after'] for p in report['P74b']['cases'][-2:]]
        self.assertAlmostEqual(sealed['stop_force'], .15)
        self.assertEqual(sealed['flow'], 0.)
        self.assertEqual(leaking['gap'], 0.)
        self.assertGreater(leaking['flow'], 0.)
        self.assertEqual(len(report['pairs']), 18)
        for group in report['groups']:
            self.assertEqual(group['scored'], 7)
            self.assertLess(group['maximum_db'], .02)
            self.assertLess(group['mae_db'], group['previous_mae_db'])

    def test_point_contact_cannot_improve_on_itself(self):
        class Control(LuthierConfig):
            def get_progressive_reed_class(self): return LinearContact

        trial = get_injector(Control()).inject(ReedResolutionTrial)
        report = trial.compare(self.evidence)
        self.assertEqual(report['verdict'], 'refuted')
        self.assertEqual(report['P74b']['verdict'], 'refuted')
        self.assertEqual(report['P71b']['verdict'], 'verified')
        for group in report['groups']:
            self.assertEqual(group['mae_db'], group['previous_mae_db'])
        changed = json.loads(self.evidence)
        changed['protocol']['max_error_db'] = 2.
        with self.assertRaisesRegex(ValueError, 'RE02 baseline mismatch'):
            trial.compare(json.dumps(changed).encode())
