"""Physical evidence stays distinct from the effective geometry translation."""
from dataclasses import replace,asdict
from pathlib import Path
import json
import unittest
import numpy as np
from pyiv import get_injector
from submediant.bowed_geometry import BowedGeometryHypothesis,BowedGeometryCompiler
from submediant.bowed_physics import scratch_model
from scripts.bowed_geometry_study import GeometryStudyConfig
from scripts.expanded_bowed_study import render
from submediant.bowed_dsp import BowedInstrumentFactory

ROOT=Path(__file__).resolve().parents[1]


def hypothesis(family='violin'):
    return BowedGeometryHypothesis.parse((ROOT/'examples/instruments/bowed-geometry'/f'{family}.json').read_text())


class BowedGeometryTests(unittest.TestCase):
    def test_reference_identity_and_only_body_scale_changes(self):
        compiler=BowedGeometryCompiler()
        for family in ('violin','viola','cello'):
            base=scratch_model(family);h=hypothesis(family);before=asdict(base)
            reference=compiler.compile(base,h,h.reference_body_length_mm)
            self.assertEqual(reference.model,base)
            small=compiler.compile(base,h,h.body_length.minimum_mm)
            large=compiler.compile(base,h,h.body_length.maximum_mm)
            self.assertGreater(small.model.resolved_profile.modes[0].frequency,large.model.resolved_profile.modes[0].frequency)
            self.assertAlmostEqual(small.model.body_scale,base.body_scale*h.reference_body_length_mm/h.body_length.minimum_mm)
            after=asdict(small.model);after['body_scale']=before['body_scale'];self.assertEqual(after,before)
            self.assertEqual(asdict(base),before)

    def test_speaking_length_is_explicitly_inactive(self):
        h=hypothesis();changed=replace(h,speaking_length=replace(h.speaking_length,nominal_mm=328.))
        compiler=BowedGeometryCompiler();base=scratch_model('violin')
        a=compiler.compile(base,h);b=compiler.compile(base,changed)
        self.assertEqual(a.model,b.model);self.assertNotEqual(a.hypothesis_identity,b.hypothesis_identity)
        self.assertIn('speaking_length',a.report()['inactive_fields'])

    def test_strict_json_and_ranges(self):
        raw=json.loads((ROOT/'examples/instruments/bowed-geometry/violin.json').read_text())
        with self.assertRaises(ValueError):BowedGeometryHypothesis.parse(json.dumps(dict(raw,wood_density=450)))
        wrong=json.loads(json.dumps(raw));wrong['body_length']['nominal_mm']=900
        with self.assertRaises(ValueError):BowedGeometryHypothesis.parse(json.dumps(wrong))
        compiler=BowedGeometryCompiler();h=hypothesis()
        with self.assertRaises(ValueError):compiler.compile(scratch_model('viola'),h)
        with self.assertRaises(ValueError):compiler.compile(scratch_model('violin'),h,350.)
        # Derived runtime bounds are rejected instead of silently clamped.
        with self.assertRaises(ValueError):compiler.compile(replace(scratch_model('violin'),body_scale=1.25),h,h.body_length.minimum_mm)

    def test_actual_graph_changes_and_repeats(self):
        injector=get_injector(GeometryStudyConfig());compiler=injector.inject(BowedGeometryCompiler);factory=injector.inject(BowedInstrumentFactory)
        base=scratch_model('violin');model=compiler.compile(base,hypothesis(),354.).model
        row=dict(source='iowa',family='violin',string='G',pitch=60,dynamic='ff',articulation='arco')
        a=render(factory,base,row);b=render(factory,model,row)
        self.assertGreater(float(np.linalg.norm(a-b)),1e-6)
        np.testing.assert_array_equal(b,render(factory,model,row))

    def test_injected_compiler_hook_is_used(self):
        class Alternate(BowedGeometryCompiler):pass
        class Custom(GeometryStudyConfig):
            def get_geometry_compiler_class(self):return Alternate
        self.assertIsInstance(get_injector(Custom()).inject(BowedGeometryCompiler),Alternate)
