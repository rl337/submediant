"""Verify native lineage and an injected slot-only selection control."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from submediant.luthier_cli import main
from submediant.luthier_lineage_trial import LineageConfig, SelectionGuard


class LineageTests(unittest.TestCase):
    def test_selection(self):
        class Slot(SelectionGuard):
            def matches(self, pin, request, candidate, equipment):
                return pin.slot == equipment.id

        class Control(LineageConfig):
            def get_selection_guard_class(self): return Slot

        with TemporaryDirectory() as folder:
            base = Path(folder)/'before'
            self.assertEqual(main(['lineage-study','--output',str(base)]),0)
            for config, verdict in ((Control(),'refuted'),(None,'verified')):
                path = Path(folder)/verdict
                self.assertEqual(main(['lineage-study','--baseline',str(base),'--output',str(path)],
                                      config=config),0)
                result = json.loads(path.read_bytes())
                self.assertEqual(result['verdict'],verdict)
                if config is None:
                    a,b,c = result['cases']
                    self.assertEqual(a['replay'],c['replay'])
                    self.assertNotEqual(a['replay'],b['replay'])
                    self.assertEqual(a['accepted'],[True,False,False])
                    self.assertEqual(a['profile_matches'],[True,False,True])
                    self.assertFalse(any(a['swaps']))
