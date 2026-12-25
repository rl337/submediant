"""STR05. Board clearance, analytic timing and bypass control."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_collision_trial import CollisionTrial, BoardContact, BoardRelease


class CollisionTests(unittest.TestCase):
    def test_crossings(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['collision-study','--output',str(a)]),0)
            self.assertEqual(main(['collision-study','--baseline',str(a),'--output',str(b)]),0)
            data = json.loads(b.read_bytes())
            self.assertEqual(data['verdict'],'verified')
            rows = data['cases']
            self.assertEqual([r['after']['peak_n'] > 0 for r in rows],
                             [False]*3+[True]*4+[False]*4+[True]*3)
            self.assertLess(rows[6]['energy_change_fraction'], -.37)
            self.assertGreater(rows[-1]['energy_change_fraction'], -.30)
            trial = get_injector(LuthierConfig()).inject(CollisionTrial)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_free_only_refuted(self):
        class Distant(BoardRelease):
            def gap(self, t): return .005

        class Free(BoardContact):
            def run(self, release, subdivisions):
                return super().run(Distant(release.amplitude_m,release.retreat_m_s), subdivisions)

        class Control(LuthierConfig):
            def get_collision_solver_class(self): return Free

        trial = get_injector(Control()).inject(CollisionTrial)
        data = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(data['verdict'],'refuted')
        self.assertEqual(sum(r['passed'] for r in data['cases']),7)
