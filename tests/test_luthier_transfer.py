"""Signed mechanical transfer and separation of the observation overlay."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_transfer_trial import TransferTrial


class TransferTests(unittest.TestCase):
    def test_transfer_cli(self):
        with TemporaryDirectory() as tmp:
            before,after = Path(tmp)/'before.json',Path(tmp)/'after.json'
            self.assertEqual(main(['transfer-study','--output',str(before)]),0)
            self.assertEqual(main(['transfer-study','--baseline',str(before),'--output',str(after)]),0)
            normal,reverse,muted,weak = json.loads(before.read_bytes())['cases']
            self.assertEqual(normal['overlay'],reverse['overlay'])
            self.assertGreater(normal['overlay']['peak_by_string'][5],0)
            self.assertEqual(normal['g02_error'][0][1],1.)
            self.assertEqual(normal['g02'],reverse['g02'])
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdict'],'verified')
            self.assertEqual(len(result['cases']),4)
            self.assertLess(result['weak']['relative_error'],.01)
            self.assertLess(result['reversal_error'],1e-6)
            self.assertGreater(result['mute_relative_change'],.01)
            for row in result['cases']:
                self.assertTrue(row['passed'])
                self.assertLess(row['energy']['final_j'],row['energy']['initial_j'])
                self.assertLess(row['reciprocity'],1e-6)
                self.assertLess(max(map(max,row['error'])),.01)

    def test_unsigned_ports_fail_and_changed_evidence_is_rejected(self):
        class Unsigned(TransferTrial):
            def assemble(self,parts,body):
                return super().assemble([replace(p,shear=abs(p.shear)) for p in parts],body)

        class Control(LuthierConfig):
            def get_transfer_trial_class(self): return Unsigned

        trial = get_injector(Control()).inject(TransferTrial)
        baseline = trial.measurement.baseline()
        result = trial.compare(json.dumps(baseline).encode())
        self.assertEqual(result['verdict'],'refuted')
        self.assertGreater(result['reversal_error'],1.)
        baseline['cases'][0]['gamma_loaded'][0] *= 2
        with self.assertRaisesRegex(ValueError,'replay mismatch'):
            trial.compare(json.dumps(baseline).encode())
