"""Synthetic scale audit, matched bending controls and winding join checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_piano_wire_study import CORE, ScaleEntry, smeared, uniform
from submediant.luthier_piano_wire_trial import PianoWireSolver, PianoWireTrial, PianoWireTrialConfig


class PianoWireTests(unittest.TestCase):
    def test_scale_and_force_controls(self):
        with TemporaryDirectory() as folder:
            before, after = (Path(folder)/name for name in ('before','after'))
            self.assertEqual(main(['piano-wire-study','--output',str(before)]),0)
            run = ['piano-wire-study','--baseline',str(before),'--output',str(after)]
            self.assertEqual(main(run),0)
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdicts'],dict(P82a='verified',synthetic_P78a='verified',
                                                     synthetic_P79a='verified'))
            self.assertEqual(len(result['audit']),18)
            self.assertEqual([r['fault'] for r in result['audit'] if r['accepted']!=r['expected']],
                             ['tension','density','tension','density','tension','tension'])
            for row in result['audit']:
                self.assertEqual(row['candidate']['accepted'],row['expected'])
            wound, plain = [r for r in result['scale'] if r['held_out']]
            self.assertGreater(wound['error_cents'],10.)
            self.assertLess(wound['after_cents'],.001)
            self.assertEqual(plain['uniform'],plain['candidate'])
            self.assertLess(result['mirror_relative'],1e-6)
            self.assertGreater(result['center_change_relative'],.01)
            for row in result['sections']:
                self.assertLess(max(row['after'].values()),.001)
                self.assertGreater(min(row['reduction'].values()),0.)
                self.assertEqual(len(row['candidate']['max_join_gaps']),2)
            replay = Path(folder)/'replay'
            self.assertEqual(main(run[:-1]+[str(replay)]),0)
            self.assertEqual(replay.read_bytes(),after.read_bytes())
            changed = json.loads(before.read_bytes())
            changed['sections'][0]['reference']['bridge_n'][1] *= -1
            before.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError,'baseline mismatch'):
                get_injector(PianoWireTrialConfig()).inject(PianoWireTrial).compare(before.read_bytes())

    def test_range_only_and_uniform_wire_refute_controls(self):
        class UniformSolver(PianoWireSolver):
            def audit(self, entry: ScaleEntry):
                return dict(accepted=entry.in_range())

            def scale(self, entry: ScaleEntry):
                return uniform(entry.key,entry.weighed_kg_m,entry.diameter_m)

            def section(self, start):
                return dict(smeared(start),max_join_gaps=[[0.]*4]*2)

        class UniformConfig(PianoWireTrialConfig):
            def get_wire_solver_class(self):
                return UniformSolver

        with TemporaryDirectory() as folder:
            before, after = (Path(folder)/name for name in ('before','after'))
            main(['piano-wire-study','--output',str(before)])
            main(['piano-wire-study','--baseline',str(before),'--output',str(after)],config=UniformConfig())
            self.assertEqual(set(json.loads(after.read_bytes())['verdicts'].values()),{'refuted'})
            self.assertAlmostEqual(ScaleEntry(**json.loads(before.read_bytes())['scale'][-1]['entry']).diameter_m,CORE)
