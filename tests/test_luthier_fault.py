"""W01 failure retention, independent states and absolute-time candidate playback."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.audio_component import BlockOptions
from submediant.guitar_candidate import GuitarCandidateFactory, GuitarPhysicsModel
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_fault_study import AbruptSwitch, digest
from submediant.luthier_fault_trial import FaultCandidateConfig, FaultChange, FaultTrial
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_strings import InstrumentCondition
from submediant.performance_model import Note


class FaultTests(unittest.TestCase):
    def test_evidence_and_live_bank(self):
        with TemporaryDirectory() as tmp:
            before,after = (Path(tmp)/name for name in ('before.json','after.json'))
            main(['fault-study','--output',str(before)])
            main(['fault-study','--baseline',str(before),'--output',str(after)])
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdict'],'refuted')
            self.assertEqual(sum(row['passed'] for row in result['cases']),6)
            evidence = json.loads(before.read_bytes())
            evidence['cases'].pop()
            with self.assertRaisesRegex(ValueError,'replay mismatch'):
                get_injector(LuthierConfig()).inject(FaultTrial).compare(json.dumps(evidence).encode())

        model = GuitarPhysicsModel()
        p = result['protocol']
        for row in result['cases']:
            case = row['after']
            with self.subTest(domain=case['domain'],string=case['string']):
                class Study(FaultCandidateConfig):
                    def get_fault_change(self):
                        return FaultChange(InstrumentCondition(**case['condition']),p['start'],p['transition_frames'])
                bank = get_injector(Study()).inject(GuitarCandidateFactory).create(model)
                string = case['string']
                notes = (Note('probe',0,p['duration'],model.tuning[string-1],p['velocity'],f'string-{string}'),)
                actual = bank.process(notes,{},p['frames']).outputs['out']
                self.assertEqual(digest(actual),case['output_sha256'])
                split = np.concatenate([b.outputs['out'] for b in bank.audio_blocks(
                    notes,{},p['frames'],BlockOptions(337))])
                np.testing.assert_array_equal(split,actual)
                if case['domain']=='tuning':
                    class Control(Study):
                        def get_fault_switch_class(self): return AbruptSwitch
                    control = get_injector(Control()).inject(GuitarCandidateFactory).create(model)
                    self.assertEqual(digest(control.process(notes,{},p['frames']).outputs['out']),
                                     row['before']['output_sha256'])

    def test_mint_bypass_and_validation(self):
        model = GuitarPhysicsModel()
        for config in (FamilyCandidateConfig(),FaultCandidateConfig()):
            bank = get_injector(config).inject(GuitarCandidateFactory).create(model)
            self.assertEqual(bank.implementation_id,'submediant.family-guitar-bank-v1')
        with self.assertRaises(ValueError):
            FaultChange(InstrumentCondition(),1,0)
