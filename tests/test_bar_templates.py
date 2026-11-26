"""Atomic bar snapshots preserve native contracts and refuse backend substitution."""
import json,tempfile,unittest
from pathlib import Path
from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,BAR_FAMILY
from submediant.bar_templates import ResolvedBarTemplate
from scripts.template_requests import from_template,audit_template
ROOT=Path(__file__).resolve().parents[1]

class BarTemplateTests(unittest.TestCase):
    def artifact(self,kind):
        name='marimba/register-v2.json' if kind=='float-response-bank' else 'xylophone/effective-tilt-v2.json'
        return json.loads((ROOT/'src/submediant/data'/name).read_text())
    def test_roundtrip_and_request_capabilities(self):
        for backend in ('float-response-bank','integer-wiggle-modal-bank'):
            with self.subTest(backend=backend),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);artifact=self.artifact(backend)
                parent=PhysicalModelTemplate('bars',BAR_FAMILY,'{"representation":"struck-modal-response"}','Structural representation only')
                child=TemplateDerivation(parent.identity,json.dumps(dict(backend=backend,artifact=artifact)),'Accepted release snapshot',BAR_FAMILY)
                resolved=child.resolve(parent)
                self.assertEqual(resolved.payload()['artifact'],artifact)
                self.assertEqual(ResolvedBarTemplate.parse(resolved.payload()).identity,resolved.identity)
                p=root/'parent';c=root/'child';p.write_text(parent.to_json());c.write_text(child.to_json())
                if backend=='float-response-bank':
                    from_template(p,c,root/'bundle','bar','Float bar request')
                    self.assertEqual(audit_template(root/'bundle').hypothesis,resolved.profile().model)
                else:
                    with self.assertRaisesRegex(ValueError,'unsupported'):from_template(p,c,root/'bundle','bar','Integer request')
                    self.assertFalse((root/'bundle').exists())
    def test_backend_mismatch_and_incomplete_inventory(self):
        for backend,other in [('float-response-bank','integer-wiggle-modal-bank'),('integer-wiggle-modal-bank','float-response-bank')]:
            artifact=self.artifact(backend)
            with self.assertRaises(ValueError):ResolvedBarTemplate(other,json.dumps(artifact))
            artifact['pins' if backend=='float-response-bank' else 'hits'].pop()
            with self.assertRaises(ValueError):ResolvedBarTemplate(backend,json.dumps(artifact))
    def test_recipe_tamper_rejected_before_synthesis(self):
        artifact=self.artifact('integer-wiggle-modal-bank')
        artifact['hits'][0]['recipeSha256']='0'*64
        with self.assertRaisesRegex(ValueError,'pin'):ResolvedBarTemplate('integer-wiggle-modal-bank',json.dumps(artifact))

    def test_strict_native_parsers_and_loader_parity(self):
        from submediant.xylophone_profile import parse_xylophone_profile,load_xylophone_profile
        from submediant.marimba_profile import parse_marimba_profile,load_marimba_profile
        for backend,parser,loader in [('integer-wiggle-modal-bank',parse_xylophone_profile,load_xylophone_profile),('float-response-bank',parse_marimba_profile,load_marimba_profile)]:
            artifact=self.artifact(backend);raw=json.dumps(artifact)
            self.assertEqual(parser(raw),loader())
            with self.assertRaisesRegex(ValueError,'Duplicate'):parser(raw[:-1]+',"version":1}')
            artifact['version']=True
            with self.assertRaises(ValueError):parser(json.dumps(artifact))
        artifact=self.artifact('float-response-bank');artifact['model']['identity']='0'*64
        with self.assertRaises(ValueError):parse_marimba_profile(json.dumps(artifact))

    def test_failed_audition_has_no_completion(self):
        from unittest.mock import patch
        from scripts.bar_hierarchy import audition
        model=ResolvedBarTemplate('integer-wiggle-modal-bank',json.dumps(self.artifact('integer-wiggle-modal-bank')))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'resolved.json';source.write_text(json.dumps(model.payload()));out=root/'out'
            with patch('submediant.xylophone_dsp.XylophoneKernelProvider.prepare',side_effect=ValueError('deliberate preparation failure')):
                with self.assertRaisesRegex(ValueError,'deliberate'):audition(source,out)
            self.assertTrue((out/'failed.json').is_file());self.assertFalse((out/'complete.json').exists())
            with self.assertRaisesRegex(ValueError,'Preserve'):audition(source,out)

if __name__=='__main__':unittest.main()
