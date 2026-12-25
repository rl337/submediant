"""REF13. Public tests use generated impulses and an in-memory manifest."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from pyiv import get_injector
from scipy.io import wavfile

from submediant import luthier_reference_archive
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_reference_archive import (ReferenceArchiveAudit, ReferencePreparation,
                                                   verified_members)


class ReferenceArchiveTests(unittest.TestCase):
    def test_prep_and_left_channel(self):
        prep = get_injector(LuthierConfig()).inject(ReferenceArchiveAudit).preparation
        source = np.zeros(48000, dtype='<f4')
        source[200] = 1.
        pcm = prep.pcm(source.tobytes(), False)
        self.assertEqual(pcm.shape, (24000,))
        self.assertEqual(pcm[100], 24575)
        output = BytesIO()
        wavfile.write(output, 48000, np.column_stack((source, -source)))
        np.testing.assert_array_equal(pcm, prep.pcm(output.getvalue(), True))
        with self.assertRaisesRegex(ValueError, 'Silent'):
            prep.pcm(bytes(source.nbytes), False)

    def test_manifest(self):
        checksum = sha256(b'payload').hexdigest()
        def check(manifest):
            with ZipFile(BytesIO(), 'w') as archive:
                archive.writestr('sample', b'payload')
                archive.writestr('SHA256SUMS', manifest)
                return verified_members(archive)
        line = checksum + '  sample\n'
        self.assertEqual(check(line), {'sample':checksum})
        for data, error in [(line*2, 'Duplicate'), ('','Incomplete'), ('bad  sample','Changed')]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError,error):
                check(data)

    def test_generated_archive_and_distinct_recaptures(self):
        def digest(data):
            return sha256(data).hexdigest()

        def wav(rate, samples):
            stream = BytesIO()
            wavfile.write(stream, rate, samples)
            return stream.getvalue()

        source = np.zeros(48000, dtype='<f4')
        source[200] = 1.
        prepared = np.zeros(24000, dtype='<i2')
        prepared[100] = 24575
        files = {'protocol.json':b'{}', 'controls.py':b'never executed'}
        baseline = dict(protocol=digest(files['protocol.json']), measurement=digest(files['controls.py']),
                        sources={}, cases={})
        cases = {}
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for key in ('piano','pluck','bow','surface'):
                name = key + ('.wav' if key=='bow' else '.f32')
                original = wav(48000,np.column_stack((source,-source))) if key=='bow' else source.tobytes()
                target = wav(24000, prepared)
                (root/name).write_bytes(original if key!='pluck' else source[::-1].tobytes())
                files['original/'+name] = original
                files[f'prepared/{key}.wav'] = files[f'reproductions/{key}.wav'] = target
                files[f'profiles/{key}.json'] = b'{}'
                baseline['sources'][key] = dict(original=digest(original),prepared=digest(target))
                cases[key] = dict(profile=digest(b'{}'),sample=digest(target),before=None)
                if key!='surface':
                    files[f'native/{key}.wav'] = target
                    baseline['cases'][key] = dict(sha256=digest(target),error=0.)
                    cases[key]['before'] = 0.
            files['reports/before.json'] = json.dumps(baseline).encode()
            pin = digest(files['reports/before.json'])
            files['reports/paired.json'] = json.dumps(dict(baseline=pin,cases=cases)).encode()
            archive, output = root/'reference.zip', root/'report.json'
            with ZipFile(archive,'w') as z:
                for name, data in files.items():
                    z.writestr(name,data)
                z.writestr('SHA256SUMS',''.join(f'{digest(d)}  {n}\n' for n,d in files.items()))
            with patch.multiple(luthier_reference_archive, ARCHIVE=digest(archive.read_bytes()),
                                PROTOCOL=baseline['protocol'], BASELINE=pin):
                self.assertEqual(main(['reference-audit','--archive',str(archive),
                                       '--captures',str(root),'--output',str(output)]),0)
            result = json.loads(output.read_bytes())
            self.assertEqual(result['verified_payloads'],len(files))
            self.assertEqual([k for k,r in result['cases'].items() if r['identity']=='new'],['pluck'])

    def test_identity_before_preparation(self):
        class NoPreparation(ReferencePreparation):
            def pcm(self, original, stereo):
                raise AssertionError('unexpected preparation')

        class Control(LuthierConfig):
            def get_reference_preparation_class(self):
                return NoPreparation

        audit = get_injector(Control()).inject(ReferenceArchiveAudit)
        self.assertIsInstance(audit.preparation, NoPreparation)
        with TemporaryDirectory() as root:
            path = Path(root)/'archive.zip'
            path.write_bytes(b'not the original')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                audit.inspect(path)
            with self.assertRaises(FileNotFoundError):
                audit.inspect(path.with_suffix('.absent'))
