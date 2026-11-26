"""Parameterized extraction preserves distinct leaf values without fitting."""
import unittest,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from dataclasses import replace
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.ukulele_profile import UkuleleProfile
from submediant.parameterized_parents import extract_parameterized

class ParameterizedParentTests(unittest.TestCase):
    def test_distinct_coefficients_and_all_compensating_values_survive(self):
        models=(GuitarPhysicsModel(damping_slope=.0032),replace(GuitarPhysicsModel(),damping_slope=.0204,pickup_fraction=.3))
        parent,children=extract_parameterized(models,'magnetic-parent')
        self.assertEqual(parent.parameters,{})
        self.assertEqual(tuple(c.resolve(parent) for c in children),models)
        for child,model in zip(children,models):
            self.assertEqual(child.overrides['damping_slope'],model.damping_slope)
            self.assertEqual(child.overrides['fundamental_t60_seconds'],model.fundamental_t60_seconds)
    def test_acoustic_contract_and_incompatible_family(self):
        models=(UkuleleProfile(),replace(UkuleleProfile(),damping_slope=.01))
        parent,children=extract_parameterized(models,'acoustic-parent')
        self.assertEqual(tuple(c.resolve(parent) for c in children),models)
        with self.assertRaises(ValueError):extract_parameterized((GuitarPhysicsModel(),UkuleleProfile()),'bad-parent')
        with self.assertRaises(ValueError):extract_parameterized((),'empty-parent')

    def test_candidate_resonance_cannot_be_silently_dropped(self):
        from scripts.parameterized_parent_study import parameterize
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'candidate.json';source.write_text('{}');out=root/'extraction'
            with patch('scripts.parameterized_parent_study.InstrumentCandidate.parse',return_value=SimpleNamespace(resonance=object())):
                with self.assertRaisesRegex(ValueError,'resonance'):parameterize([source],out)
            self.assertFalse(out.exists())

if __name__=='__main__':unittest.main()
