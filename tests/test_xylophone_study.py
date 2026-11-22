"""Study export preserves destinations when late procedural rendering fails."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant.audio_component import DeviceAudio
from submediant.xylophone_compiler import XylophoneCompiler
from scripts.xylophone_study import study_spec,render_audition


class XylophoneStudyTests(unittest.TestCase):
    def test_late_render_failure_preserves_existing_or_absent_wav(self):
        model=XylophoneCompiler().compile(study_spec(),policy='pitch-anchored-prior')
        class BrokenSession:
            identity='test-failure'
            def blocks(self,*args):
                yield DeviceAudio({'out':np.zeros(31)},{})
                raise ValueError('late headroom failure')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'audition.wav'
            for existing in (False,True):
                with self.subTest(existing=existing):
                    if existing: path.write_bytes(b'previous master')
                    with patch('scripts.xylophone_study.xylophone_session',return_value=BrokenSession()):
                        with self.assertRaisesRegex(ValueError,'late headroom'): render_audition(model,path)
                    self.assertEqual(list(Path(directory).iterdir()),[path] if existing else [])
                    if existing: self.assertEqual(path.read_bytes(),b'previous master')


if __name__=='__main__': unittest.main()
