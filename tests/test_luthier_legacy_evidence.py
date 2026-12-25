"""REF12 archive integrity and split controls without corpus reads."""
from hashlib import sha256
import json
import unittest

from scripts import luthier2_legacy_evidence as archive


class LegacyEvidenceTests(unittest.TestCase):
    def test_partitions_and_identity(self):
        hashes = {}

        def read(path):
            data = path.read_bytes()
            hashes[str(path.relative_to(archive.ROOT))] = sha256(data).hexdigest()
            return json.loads(data)

        bars = archive.bars(read)
        self.assertEqual(bars['later_train_overlap'],list(range(48,60,2)))
        self.assertEqual(bars['later_prediction_overlap'],list(range(49,60,2)))
        self.assertEqual(archive.violin(read)['kreisler_pdf_page'],5)
        self.assertEqual(archive.percussion(read)['scores_db']['ride_oh'],[4.786,4.773])
        read(archive.STUDIES/'cello-reference-fit.json')
        archive.verify(hashes)
        hashes.popitem()
        with self.assertRaisesRegex(ValueError,'source drift'):
            archive.verify(hashes)
        with self.assertRaisesRegex(ValueError,'Overlapping'):
            archive.partition([1,2],[2,3])
