"""Exercise changed archives, failed preparation and contaminated study evidence."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.provenance import CelloWindow
from submediant.reference_provenance import CapturePreparation, ReferenceLedger


def story(name):
    return next(s for s in read_stories() if s.id == 'fangore_'+name)


class ProvenanceTests(unittest.TestCase):
    def test_archive_digest_precedes_parsing(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'source.zip'
            path.write_bytes(b'wrong file')
            with self.assertRaisesRegex(ValueError, 'Changed reference'):
                ReferenceLedger().payloads(path, '0'*64)

    def test_manifest_is_complete_unique_and_exact(self):
        ledger = ReferenceLedger()
        with TemporaryDirectory() as folder:
            path = Path(folder)/'source.zip'
            line = sha256(b'original').hexdigest()+'  first\n'
            for manifest, payload, error in ((line, b'original', None),
                                             (line, b'changed', 'Changed payload'),
                                             (line*2, b'original', 'Invalid manifest entry'),
                                             (line.replace('first', 'other'), b'original', 'Incomplete')):
                with ZipFile(path, 'w') as package:
                    package.writestr('SHA256SUMS', manifest)
                    package.writestr('first', payload)
                digest = sha256(path.read_bytes()).hexdigest()
                with self.subTest(error=error):
                    if error:
                        with self.assertRaisesRegex(ValueError, error):
                            ledger.payloads(path, digest)
                    else:
                        self.assertEqual(ledger.payloads(path, digest), {'first': b'original'})

    def test_required_local_evidence_cannot_fall_back(self):
        with TemporaryDirectory() as folder, patch.dict('os.environ', SUBMEDIANT_REFERENCE_ROOT=folder):
            for name, missing in [('source_inventory', 'R01.zip'), ('compare_builds', 'instrument.inc')]:
                with self.subTest(name=name), self.assertRaisesRegex(AssertionError, missing):
                    new_runner().run(story(name))

    def test_misaligned_resampling(self):
        class Late(CapturePreparation):
            def pcm(self, *args):
                return np.roll(super().pcm(*args), 1)

        class Broken(AcceptanceConfig):
            def get_capture_preparation_class(self): return Late

        with patch.dict('os.environ', clear=False) as env:
            env.pop('SUBMEDIANT_REFERENCE_ROOT', None)
            with self.assertRaisesRegex(AssertionError, 'expected impulse_match'):
                new_runner(Broken).run(story('source_inventory'))

    def test_constant_cello_spectrum_fails(self):
        class Flat(CelloWindow):
            def spectrum(self, *args):
                return np.zeros(12)

        class Broken(AcceptanceConfig):
            def get_cello_window_class(self): return Flat

        with self.assertRaisesRegex(AssertionError, 'expected error_db'):
            new_runner(Broken).run(story('score_windows'))

    def test_correction_cannot_change_the_catalogue(self):
        class Mutating(ReferenceLedger):
            def corrected(self, record, correction):
                record.update(super().corrected(record, correction))
                return record

        class Broken(AcceptanceConfig):
            def get_reference_ledger_class(self): return Mutating

        with self.assertRaisesRegex(AssertionError, 'Changed original'):
            new_runner(Broken).run(story('catalogue_locator'))

    def test_duplicate_observations_and_empty_roles(self):
        ledger = ReferenceLedger()
        for roles in [([1], [1]), ([1, 1],), ([1], [])]:
            with self.assertRaises(ValueError):
                ledger.partition(*roles)
