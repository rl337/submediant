import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch,Mock
import numpy as np
from scripts.physics_batch_study import run_target,checked
from submediant.batch_trial_models import prior

class BatchLifecycleTests(unittest.TestCase):
    def fixture(self,root):
        (root/'protocol.json').write_text('{}')
        slots=[dict(id=role,role=role,pitch=40,frames=128,velocity=.56,seed=337) for role in ('train','evaluation')]
        target=dict(id='cedar-bass',slots=slots,priors={p:prior('cedar-bass',p).payload() for p in ('scratch','extended')},exposure='fixture')
        return dict(targets=[target],search=dict(max_trials=1),scope='fixture',unvalidated=[])
    def test_failed_fit_never_opens_evaluation_or_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);protocol=self.fixture(root);seen=[]
            def load(slot,p):seen.append(slot['role']);return np.ones(128)*.1,dict(f0=82.4)
            with patch('scripts.physics_batch_study.checked',return_value=protocol),patch('scripts.physics_batch_study.get_injector',return_value=Mock()),patch('scripts.physics_batch_study.load_slot',side_effect=load),patch('scripts.physics_batch_study.fit_one',side_effect=ValueError('failed fit')):
                with self.assertRaisesRegex(ValueError,'failed fit'):run_target(root,'cedar-bass')
                with self.assertRaisesRegex(ValueError,'Preserve'):run_target(root,'cedar-bass')
            self.assertEqual(seen,['train']);self.assertFalse((root/'cedar-bass/frozen.json').exists());self.assertTrue((root/'cedar-bass/failed.json').exists())
    def test_invalid_registration_rejects_before_decoding(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'protocol.json').write_text('{}');(root/'source.zip').write_bytes(b'changed')
            (root/'registered.json').write_text(json.dumps(dict(protocol_sha256='0'*64,source_sha256='0'*64)))
            with patch('scripts.physics_batch_study.load_slot') as reader:
                with self.assertRaisesRegex(ValueError,'registration'):run_target(root,'cedar-bass')
                reader.assert_not_called()
            self.assertFalse((root/'cedar-bass').exists())

    def test_evaluation_requires_both_frozen_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);protocol=self.fixture(root);seen=[];service=Mock()
            service.implementation_identity.return_value=['fixture'];service.compare.return_value={}
            injector=Mock();injector.inject.return_value=service
            def load(slot,p):
                if slot['role']=='evaluation':
                    frozen=json.loads((root/'cedar-bass/frozen.json').read_text())
                    self.assertEqual(set(frozen['models']),{'scratch-prior','scratch-fit','extended-prior','extended-fit'})
                    self.assertEqual(set(frozen['fits']),{'scratch','extended'})
                seen.append(slot['role']);return np.ones(128)*.1,dict(f0=82.4)
            def fit(renderer,analyzer,model,rows,cap):return model,dict(baseline_loss=0,training_loss=0)
            with patch('scripts.physics_batch_study.checked',return_value=protocol),patch('scripts.physics_batch_study.get_injector',return_value=injector),patch('scripts.physics_batch_study.load_slot',side_effect=load),patch('scripts.physics_batch_study.fit_one',side_effect=fit),patch('scripts.physics_batch_study.vector',return_value=np.zeros(2)),patch('scripts.physics_batch_study.predicted',return_value=np.ones(128)*.1),patch('scripts.physics_batch_study.wav_file'):
                run_target(root,'cedar-bass')
            self.assertEqual(seen[0],'train');self.assertIn('evaluation',seen);self.assertTrue((root/'cedar-bass/complete.json').exists())

if __name__=='__main__':unittest.main()
