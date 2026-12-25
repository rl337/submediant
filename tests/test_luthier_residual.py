"""XA21. Signed energy and the RE09 prerequisite."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_hiss_study import HissMeasurement
from submediant.luthier_residual_trial import ResidualMixer, ResidualTrial


class ResidualTests(unittest.TestCase):
    def test_grids(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['residual-study', '--output', str(before)]), 0)
            self.assertEqual(main(['residual-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            report = json.loads(after.read_bytes())
            self.assertEqual(report['verdict'], 'verified')
            self.assertEqual([g['initial_misses'] for g in report['groups']], [11, 2])
            self.assertEqual(sum(len(c['windows']) for c in report['cases']), 200)
            self.assertAlmostEqual(report['largest_frames'], 48.55868, places=4)
            changed = json.loads(before.read_bytes())
            changed['cases'][0]['windows'][0]['cross'] = 0
            with self.assertRaisesRegex(ValueError, 'XA21 baseline mismatch'):
                get_injector(LuthierConfig()).inject(ResidualTrial).compare(json.dumps(changed))

    def test_missing_interaction_blocks_prediction(self):
        class Independent(ResidualMixer):
            def energy(self, dry, direct, cross):
                return dry + direct

        class Control(LuthierConfig):
            def get_residual_mixer_class(self):
                return Independent

        with self.assertRaisesRegex(ValueError, 'XA21 failed'):
            get_injector(Control()).inject(HissMeasurement).baseline()
