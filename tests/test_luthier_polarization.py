"""XS06, XS07 and XS10. Separate transducer nulls from lost energy."""
import json
from math import exp
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_polarization_trial import PolarizationSolver, PolarizationTrial


class PolarizationTests(unittest.TestCase):
    def test_motion_and_nulls(self):
        with TemporaryDirectory() as root:
            a,b = Path(root)/'before',Path(root)/'after'
            self.assertEqual(main(['polarization-study','--output',str(a)]),0)
            self.assertEqual(main(['polarization-study','--baseline',str(a),'--output',str(b)]),0)
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdicts'],dict(XS06='verified',XS07='verified',XS10='verified'))
            self.assertEqual(len(result['targets']),6)
            for row in result['targets']:
                self.assertTrue(row['identical_dry'])
                self.assertEqual(row['delay_frames'],70)
                self.assertAlmostEqual(row['energy_j'][-1]*1e4,exp(-row['target']['decay_s']))
            beat = result['targets'][1]
            self.assertGreater(beat['velocity_m_s'][1][4],0.)
            self.assertLess(beat['velocity_m_s'][0][4],0.)
            for channel in beat['pickups_m_s']:
                self.assertGreater(channel[0],.1)
                self.assertAlmostEqual(channel[4],0.)
                self.assertAlmostEqual(channel[-1],channel[0])
            self.assertEqual(len(result['modes']),6)
            for i in (0,3):
                node,narrow,wide = [r['after'] for r in result['modes'][i:i+3]]
                self.assertAlmostEqual(node['displacement'][0],0.)
                self.assertGreater(node['force'][0],12.)
                self.assertAlmostEqual(narrow['displacement'][0],wide['displacement'][0])
                self.assertGreater(narrow['velocity_s'][-1],1000.)
                self.assertAlmostEqual(wide['velocity_s'][-1],0.)
            frozen = json.loads(a.read_bytes())
            frozen['targets'][1]['energy_j'][0] = 0
            with self.assertRaisesRegex(ValueError,'Polarization baseline mismatch'):
                get_injector(LuthierConfig()).inject(PolarizationTrial).compare(json.dumps(frozen))

    def test_injected_controls(self):
        class Absolute(PolarizationSolver):
            def pickup(self,string,mount):
                return string

        class NoStorage(PolarizationSolver):
            def motion(self,*args):
                q,v = super().motion(*args)
                return 0*q,v

        class NoForce(PolarizationSolver):
            def fourth(self,row):
                return dict(super().fourth(row),force=[0.]*3)

        class Control(LuthierConfig):
            def get_polarization_solver_class(self):
                return solver

        original = get_injector(LuthierConfig()).inject(PolarizationTrial)
        raw = json.dumps(original.measurement.baseline()).encode()
        for solver,failed in ((Absolute,'XS06'),(NoStorage,'XS07'),(NoForce,'XS10')):
            trial = get_injector(Control()).inject(PolarizationTrial)
            result = trial.compare(raw)
            self.assertEqual(result['verdict'],'refuted')
            self.assertEqual([k for k,v in result['verdicts'].items() if v=='refuted'],[failed])
        self.assertEqual(original.compare(raw)['verdict'],'verified')
