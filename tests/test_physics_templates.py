"""Parent resolution preserves exact executable physics and rejects live drift."""
import json,unittest
from dataclasses import replace
import numpy as np
from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,FAMILY
from submediant.guitar_candidate import GuitarPhysicsModel,GuitarPhysicsBank,GuitarPhysicsCompiler,GuitarCandidateOptions
from submediant.performance_model import Note

class PhysicsTemplateTests(unittest.TestCase):
    def parent(self):return PhysicalModelTemplate('magnetic-string',FAMILY,json.dumps(dict(mode_count=48,output_scale=.025,release_frames=2400)),'Shared experiment settings; not learned physical constants')
    def test_resolved_model_is_exact_and_plays_without_template(self):
        parent=self.parent();model=GuitarPhysicsModel(pluck_fraction=.064,pickup_fraction=.2997,pickup_width=.01486)
        overrides={k:v for k,v in model.payload().items() if k not in parent.parameters}
        child=TemplateDerivation(parent.identity,json.dumps(overrides),'Independent fitted values retained')
        resolved=TemplateDerivation.parse(child.to_json()).resolve(PhysicalModelTemplate.parse(parent.to_json()))
        self.assertEqual(model.payload(),resolved.payload())
        serialized=json.dumps(resolved.payload());del child,parent,resolved
        standalone=GuitarPhysicsModel.parse(json.loads(serialized))
        notes=(Note('n',0,2000,52,.4,'string-3'),)
        def render(m):return GuitarPhysicsBank(m,GuitarPhysicsCompiler(),GuitarCandidateOptions()).process(notes,{},6000).outputs['out']
        np.testing.assert_array_equal(render(model),render(standalone))
    def test_parent_drift_and_mutation(self):
        parent=self.parent();child=TemplateDerivation(parent.identity,json.dumps(GuitarPhysicsModel().payload()),'All child parameters explicit')
        changed=replace(parent,evidence='A changed parent is a new identity')
        with self.assertRaisesRegex(ValueError,'digest'):child.resolve(changed)
        values=parent.parameters;values['mode_count']=12
        self.assertEqual(parent.parameters['mode_count'],48)
        self.assertEqual(parent.identity,PhysicalModelTemplate.parse(parent.to_json()).identity)
        raw=json.loads(parent.to_json());raw['parameters']['mode_count']=12
        with self.assertRaisesRegex(ValueError,'pin'):PhysicalModelTemplate.parse(json.dumps(raw))
    def test_missing_unknown_incompatible_units_and_family(self):
        parent=self.parent()
        with self.assertRaises(ValueError):TemplateDerivation(parent.identity,'{}','Missing parameters').resolve(parent)
        for raw in ({'body_length_m':1},{'pickup_width':{'value':1,'unit':'mm'}},{'mode_count':True}):
            with self.subTest(raw=raw),self.assertRaises((ValueError,TypeError)):TemplateDerivation(parent.identity,json.dumps(raw),'Invalid override')
        with self.assertRaises(ValueError):replace(parent,family='acoustic-endpoint-string')

    def test_coupled_validation_uses_resolved_parent_and_handling_null(self):
        from submediant.string_handling import StringHandlingProfile
        base=GuitarPhysicsModel(pickup_fraction=.03,pickup_width=.02,handling=StringHandlingProfile.electric_prior())
        parent=PhysicalModelTemplate('narrow',FAMILY,json.dumps(base.payload()),'Full validated parent')
        # A width is individually legal, but incompatible with this parent position.
        child=TemplateDerivation(parent.identity,json.dumps(dict(pickup_width=.08)),'Legal field; coupled geometry checked at resolution')
        with self.assertRaisesRegex(ValueError,'aperture'):child.resolve(parent)
        corrected=TemplateDerivation(parent.identity,json.dumps(dict(pickup_width=.08,pickup_fraction=.2)),'Compatible coupled override').resolve(parent)
        self.assertEqual(corrected.pickup_width,.08)
        self.assertEqual(corrected.handling,base.handling)
        disabled=TemplateDerivation(parent.identity,'{"handling":null}','Explicitly disable optional observations').resolve(parent)
        self.assertIsNone(disabled.handling)
        self.assertNotIn('handling',disabled.payload())
    def test_strict_json_and_immutable_evidence(self):
        parent=self.parent()
        for raw in ('{"mode_count":48,"mode_count":12}','{"output_scale":NaN}',' '*1_000_001):
            with self.assertRaises(ValueError):TemplateDerivation(parent.identity,raw,'Invalid JSON')
        with self.assertRaises(ValueError):replace(parent,evidence={'mutable':'evidence'})

if __name__=='__main__':unittest.main()
