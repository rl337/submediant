"""Pinned request-generation bundles and independent acoustic contracts."""
import json,tempfile,unittest
from pathlib import Path
from dataclasses import asdict,replace
from unittest.mock import patch
from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,FAMILY,ACOUSTIC_FAMILY
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.ukulele_profile import UkuleleProfile
from submediant.physical_modeler import ModelingRequest
from scripts.template_requests import from_template,audit_template,build_template

class TemplateRequestTests(unittest.TestCase):
    def fixture(self,root,acoustic=False):
        family=ACOUSTIC_FAMILY if acoustic else FAMILY
        model=UkuleleProfile() if acoustic else GuitarPhysicsModel()
        payload=asdict(model) if acoustic else model.payload()
        parent=PhysicalModelTemplate('parent',family,'{}','Explicit structural contract')
        child=TemplateDerivation(parent.identity,json.dumps(payload),'Complete leaf parameters',family)
        p=root/'parent.json';c=root/'child.json';p.write_text(parent.to_json());c.write_text(child.to_json())
        return p,c,model
    def test_complete_request_survives_parent_removal(self):
        for acoustic in (False,True):
            with self.subTest(acoustic=acoustic),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);p,c,model=self.fixture(root,acoustic);out=root/'request'
                from_template(p,c,out,'request','Modeler input from pinned parent')
                request=audit_template(out);self.assertEqual(request.hypothesis,model)
                raw=(out/'request.json').read_text();p.unlink();c.unlink()
                self.assertEqual(ModelingRequest.parse(raw).hypothesis,model)
                with self.assertRaisesRegex(ValueError,'Preserve'):from_template(out/'parent.json',out/'derivation.json',out,'r','Must not overwrite')
                (out/'parent.json').write_text((out/'parent.json').read_text()+' ')
                with self.assertRaisesRegex(ValueError,'bytes'):audit_template(out)
    def test_acoustic_cross_constraints_and_family_rejection(self):
        model=UkuleleProfile();parent=PhysicalModelTemplate('acoustic',ACOUSTIC_FAMILY,json.dumps(asdict(model)),'Endpoint force, not pickup voltage')
        child=TemplateDerivation(parent.identity,'{"body_dry":1}','Individually valid but jointly too loud',ACOUSTIC_FAMILY)
        with self.assertRaisesRegex(ValueError,'L1'):child.resolve(parent)
        with self.assertRaises(ValueError):TemplateDerivation(parent.identity,'{"pickup_width":0.02}','Wrong observation',ACOUSTIC_FAMILY)
        wrong=TemplateDerivation(parent.identity,json.dumps(GuitarPhysicsModel().payload()),'Wrong family')
        with self.assertRaisesRegex(ValueError,'family'):wrong.resolve(parent)
        rebuilt=TemplateDerivation.parse(TemplateDerivation(parent.identity,'{}','Inherit acoustic',ACOUSTIC_FAMILY).to_json()).resolve(parent)
        self.assertEqual(rebuilt,model)
    def test_failed_build_cannot_claim_verified_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p,c,_=self.fixture(root);bundle=root/'bundle';out=root/'build'
            from_template(p,c,bundle,'r','Frozen parent')
            with patch('scripts.physical_modeler.build',side_effect=ValueError('deliberate compile failure')):
                with self.assertRaisesRegex(ValueError,'deliberate'):build_template(bundle,out)
            self.assertTrue((out/'failed.json').is_file());self.assertFalse((out/'complete.json').exists())
            self.assertEqual(audit_template(out/'template').identity,audit_template(bundle).identity)
    def test_pin_failure_precedes_output_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p,c,_=self.fixture(root)
            data=json.loads(p.read_text());data['evidence']='Tampered';p.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'pin'):from_template(p,c,root/'out','r','Bad input')
            self.assertFalse((root/'out').exists())

if __name__=='__main__':unittest.main()
