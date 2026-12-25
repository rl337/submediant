"""RE09. Preserve negative results, holdouts and unchanged controls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_hiss_trial import HissTrial


class HissTests(unittest.TestCase):
    def test_holdouts(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['hiss-study', '--output', str(before)]), 0)
            self.assertEqual(main(['hiss-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            report = json.loads(after.read_bytes())
            self.assertEqual(report['verdict'], 'refuted')
            self.assertEqual({c['seed'] for c in report['shifts']}, {17, 29})
            self.assertEqual(len(report['groups']), 4)
            for group in report['groups']:
                self.assertFalse(group['passed'])
                self.assertEqual(len(group['cases']), 48)
                self.assertEqual({c['seed'] for c in group['cases']}, {251, 307, 379})
                for case in group['cases']:
                    if group['channel'] == 'dry' or case['edge_mm'] == 10:
                        self.assertEqual(case['previous'], case['candidate'])
                    else:
                        self.assertNotEqual(case['separate'], case['candidate'])
                if group['channel'] == 'hiss':
                    short = group['short_frames']
                    self.assertEqual(short['candidate'] < short['previous'], group['aim_um'] == 0)
                    self.assertLess(short['candidate'], short['separate'])
            changed = json.loads(before.read_bytes())
            changed['groups'][0]['cases'].pop()
            with self.assertRaisesRegex(ValueError, 'RE09 baseline mismatch'):
                get_injector(LuthierConfig()).inject(HissTrial).compare(json.dumps(changed))
