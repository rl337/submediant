"""RE13. Qualified replication requires both fresh and pooled evidence."""
import json
import unittest

from pyiv import get_injector
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_dry_replication_trial import DryReplicationTrial
from submediant.luthier_dry_onset_trial import DryOnsetSolver


class ReplicationTests(unittest.TestCase):
    def test_independent_failure(self):
        trial = get_injector(LuthierConfig()).inject(DryReplicationTrial)
        report = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(report['verdict'],'refuted')
        for group in report['groups']:
            self.assertEqual(len(group['cases']),302)
            self.assertFalse(group['passed'])
            self.assertFalse(group['qualified'])
            grids = group['grids']
            self.assertEqual([grid['count'] for grid in grids.values()],[54,80,168])
            self.assertEqual(grids['XA22']['passed'],group['aim_um']==0)
            self.assertTrue(grids['RE12']['passed'])
            self.assertFalse(grids['RE13']['passed'])
            self.assertGreater(group['primary_frames']['candidate'],group['primary_frames']['output'])

    def test_replacement_and_evidence(self):
        class Silent(DryOnsetSolver):
            def predict(self, curve, ramp):
                return [0.]*3, [0.]*3

        class Control(LuthierConfig):
            def get_dry_onset_solver_class(self):
                return Silent

        trial = get_injector(Control()).inject(DryReplicationTrial)
        baseline = trial.measurement.baseline()
        report = trial.compare(json.dumps(baseline).encode())
        for group in report['groups']:
            self.assertFalse(any(g['passed'] for g in group['grids'].values()))
            self.assertTrue(all(c['candidate']==[0.]*3 for c in group['cases']))
        baseline['groups'][0]['cases'].pop()
        with self.assertRaisesRegex(ValueError,'RE13 baseline mismatch'):
            trial.compare(json.dumps(baseline).encode())
