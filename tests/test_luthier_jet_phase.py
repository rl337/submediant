"""Phase-sensitive prediction uses only the fixed pre-onset observation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from submediant.luthier_cli import main
from submediant.luthier_jet_phase_study import dry_target
from submediant.luthier_lag_trial import LagMeter


class JetPhaseTests(unittest.TestCase):
    def test_onset_overlap(self):
        good = [[336,290,337,-1.,1.]]*3
        self.assertEqual(dry_target(LagMeter(),[good]*3),([289.5]*3,1))
        bad = [[336,289,337,-1.,1.]]*3
        with self.assertRaisesRegex(ValueError,'includes onset'):
            dry_target(LagMeter(),[good,good,bad])

    def test_groups_and_injected_null(self):
        from submediant.luthier_jet_phase_config import JetPhaseConfig
        from pyiv import get_injector
        from submediant.luthier_jet_phase_trial import JetPhaseSolver, JetPhaseTrial

        class Bypass(JetPhaseSolver):
            def predict(self, fit, ramp, mode):
                return [0.,0.,0.]

        class NullConfig(JetPhaseConfig):
            def get_jet_phase_solver_class(self): return Bypass

        with TemporaryDirectory() as d:
            a,b,c = [Path(d)/name for name in ('base','null','trial')]
            name = 'jet-phase-study'
            self.assertEqual(main([name,'--output',str(a)]),0)
            args = [name,'--baseline',str(a),'--output']
            self.assertEqual(main([*args,str(b)],config=NullConfig()),0)
            self.assertEqual(main([*args,str(c)]),0)
            control = json.loads(b.read_bytes())
            actual = json.loads(c.read_bytes())
            self.assertEqual(len(actual['groups']),4)
            for g,h in zip(actual['groups'],control['groups'],strict=True):
                self.assertFalse(h['passed'])
                self.assertTrue(all(r['candidate']==r['unchanged'] for r in h['cases']))
                self.assertTrue(any(r['candidate']!=r['unchanged'] for r in g['cases']))
                self.assertTrue({r['seed'] for r in g['training']}.isdisjoint(r['seed'] for r in g['cases']))
                self.assertEqual(g['scores']['fresh']['count'],320 if g['study']=='RE18' else 384)
                if g['study']=='RE19':
                    self.assertEqual(g['scores']['pooled']['count'],1390)
                self.assertEqual(g['passed'],all(all(s['checks'].values()) for s in g['scores'].values()))
            trial = get_injector(JetPhaseConfig()).inject(JetPhaseTrial)
            with self.assertRaisesRegex(ValueError,'baseline mismatch'):
                trial.compare(b'{}')
