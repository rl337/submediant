"""Check the flute meters and independent failure controls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_flute_boundary_config import FluteBoundaryConfig
from submediant.luthier_flute_boundary_trial import FluteBoundaryTrial, JetQuadrature


class FluteBoundaryTests(unittest.TestCase):
    def test_prefix_units_and_support(self):
        meter = JetQuadrature()
        t = np.arange(288)/48000
        x = .032*np.sin(2*np.pi*1310*t+.3)
        np.testing.assert_allclose(meter.project(x),.032*np.array([np.sin(.3),np.cos(.3)]),atol=1e-12)
        for invalid in (x[:-1], np.append(x,0), np.full(288,np.nan)):
            with self.assertRaisesRegex(ValueError,'prefix'):
                meter.project(invalid)

    def test_cli_injection_and_replay(self):
        class LostPhase(JetQuadrature):
            def resolve(self, sums):
                return [0.,0.]

        class Override(FluteBoundaryConfig):
            def get_jet_quadrature_class(self):
                return LostPhase

        with TemporaryDirectory() as d:
            a,b,c = [Path(d)/name for name in ('before','after','control')]
            name = 'flute-boundary-study'
            self.assertEqual(main([name,'--output',str(a)]),0)
            args = [name,'--baseline',str(a),'--output']
            self.assertEqual(main([*args,str(c)],config=Override()),0)
            self.assertEqual(main([*args,str(b)]),0)
            self.assertEqual(json.loads(c.read_bytes())['verdicts'],
                             dict(XA24='refuted',XA02='verified',XA03='verified'))
            result = json.loads(b.read_bytes())
            self.assertEqual(result['verdicts'],dict.fromkeys(('XA24','XA02','XA03'),'verified'))
            self.assertEqual(len(result['prefix']),20)
            self.assertEqual([r['duplicate'] for r in result['foot']],[False,False,True])
            self.assertTrue(all(r['shift_cents'] < -5 for r in result['tilt'] if r['area_mm2']==55))
            trial = get_injector(FluteBoundaryConfig()).inject(FluteBoundaryTrial)
            self.assertEqual(trial.compare(a.read_bytes()),result)
            changed = json.loads(a.read_bytes())
            changed['prefix'][0]['local_sums'][0][0] += .001
            with self.assertRaisesRegex(ValueError,'baseline mismatch'):
                trial.compare(json.dumps(changed).encode())
