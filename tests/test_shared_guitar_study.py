"""Access boundaries for retrospective grouped fitting."""
import unittest,tempfile,json
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import Mock,patch
import numpy as np
from scripts.shared_guitar_study import load_rows,mean_by_pitch,score
from submediant.physical_modeler import CorpusEntry
from dataclasses import asdict

class SharedStudyTests(unittest.TestCase):
    def test_reader_opens_only_requested_role(self):
        entries=[]
        for index,role in enumerate(('fit','retrospective-scoring')):
            entry=CorpusEntry('slot-'+str(index),'note.wav',str(index)*64,60,'string-5',261.625565,'train','Documented source','CC0','Aligned900ms','Historically exposed')
            entries.append(dict(asdict(entry),study_role=role))
        reader=Mock();reader.read.return_value=np.zeros(21600)
        service=SimpleNamespace(reader=reader,guitars=Mock())
        result=load_rows(service,dict(entries=entries,manifest='build/fixture/corpus.json'),'fit')
        self.assertEqual(len(result),1);self.assertEqual(reader.read.call_args.args[0].id,'slot-0')
        reader.read.assert_called_once()
    def test_round_robins_do_not_reweight_pitch(self):
        self.assertEqual(mean_by_pitch([(40,1),(40,1),(40,1),(60,3)]),2)

    def test_original_reserved_and_evaluation_are_rejected(self):
        for role in ('reserved','evaluation'):
            service=Mock()
            with self.assertRaisesRegex(ValueError,'original training'):
                load_rows(service,dict(entries=[dict(role=role,study_role='fit')]),'fit')
            service.reader.read.assert_not_called()
    def test_invalid_freeze_precedes_reader_and_opening(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'fit').mkdir();(root/'fit/frozen.json').write_text('{}')
            (root/'fit/complete.json').write_text(json.dumps(dict(frozen_sha256='0'*64)))
            with patch('scripts.shared_guitar_study.checked',return_value={}),patch('scripts.shared_guitar_study.get_injector') as inject:
                with self.assertRaisesRegex(ValueError,'Frozen'):score(root)
                inject.assert_not_called()
            self.assertFalse((root/'scoring').exists())

if __name__=='__main__':unittest.main()
