"""XS01 and XK30 playback boundaries and paired failure controls."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_playback_coverage_trial import (
    PlaybackCoverageTrial, PlaybackIntervention, PlaybackTrialConfig,
)


class PlaybackCoverageTests(unittest.TestCase):
    def test_export_replay_and_controls(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            command = 'playback-coverage-study'
            self.assertEqual(main([command,'--output',str(before)]),0)
            self.assertEqual(main([command,'--baseline',str(before),'--output',str(after)]),0)
            report = json.loads(after.read_bytes())
            self.assertEqual(report['baseline_sha256'],sha256(before.read_bytes()).hexdigest())
            self.assertTrue(report['fresh_replay'])
            self.assertEqual(len(report['cases']),12)
            self.assertEqual(len(report['paired']),14)
            for key,retry in (('XS01','RE17'),('XK30','RE16')):
                rows = [r for r in report['paired'] if r['study']==key]
                self.assertTrue(rows)
                self.assertTrue(all(r['expected'] and r['refined'] for r in rows))
                self.assertEqual(report['verdicts'][retry],'verified')
                # Exact last-bit parity can vary across FFT implementations.
                strict = all(r['passed'] for r in rows)
                self.assertEqual(report['verdicts'][key],'verified' if strict else 'refuted')
            for row in report['cases']:
                self.assertEqual([p['size'] for p in row['partitions']],[1021,509])
                self.assertTrue(all(p['same_pcm16'] for p in row['partitions']))
            changed = {(r['after']['name'],r['control']) for r in report['paired']
                       if r['peak_difference']>0}
            self.assertEqual(changed,{('physical','primary'),('ukulele','primary'),
                                      ('bar','primary'),('keyboard','primary'),('rock-v2','delayed')})
            for name in ('rock-v1','rock-v2'):
                row = next(r for r in report['paired'] if r['after']['name']==name)
                self.assertEqual(row['after']['events'],['open','first','close','second'])

    def test_injected_missing_parameter_changes(self):
        class Ignored(PlaybackIntervention):
            def pluck(self, model):
                return model

            def board(self, model):
                return model

            def strike(self, probe):
                return probe

        class Control(PlaybackTrialConfig):
            def get_playback_intervention_class(self):
                return Ignored

        trial = get_injector(Control()).inject(PlaybackCoverageTrial)
        before = trial.measurement.baseline()
        report = trial.compare(json.dumps(before).encode())
        self.assertEqual(set(report['verdicts'].values()),{'refuted'})
        failed = [row['after']['name'] for row in report['paired'] if not row['expected']]
        self.assertEqual(failed,['physical','ukulele','keyboard','rock-v2'])
        before['cases'][0]['whole'] = '0'*64
        with self.assertRaisesRegex(ValueError,'baseline mismatch'):
            trial.compare(json.dumps(before).encode())
