"""The evaluation command cannot decode held-out files before a valid freeze."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.mallet_transfer_experiment import evaluate,claim_test_access,code_paths


class MalletHoldoutGateTests(unittest.TestCase):
    def test_exclusive_marker_and_dependency_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'test-access.json'
            claim_test_access(path,dict(freeze='one'))
            with self.assertRaises(ValueError):claim_test_access(path,dict(freeze='two'))
            self.assertEqual(json.loads(path.read_text()),dict(freeze='one'))
        paths=code_paths()
        for required in ('src/submediant/audio_component.py','src/submediant/xylophone_runtime.py',
                         'src/submediant/xylophone_compiler.py','src/submediant/data/percussion/dot-rock-v2.json'):
            self.assertIn(required,paths)
    def test_missing_or_invalid_freeze_stops_before_any_test_decode(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            for document in (None,{}):
                with self.subTest(freeze=document):
                    if document is not None:(output/'fit.freeze.json').write_text(json.dumps(document))
                    with patch('scripts.mallet_transfer_experiment.read_scale') as reader:
                        with self.assertRaises(ValueError):evaluate(output,{})
                        reader.assert_not_called()
                    self.assertFalse((output/'test-access.json').exists())


if __name__=='__main__':unittest.main()
