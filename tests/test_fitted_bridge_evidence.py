"""Archive integrity checks never need the private research corpus."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from scripts.fitted_bridge_evidence import verify_archive
from submediant.mallet_transfer_study import frozen_digest
from submediant.mallet_response_graph import ResponseParameters


class FittedBridgeEvidenceTests(unittest.TestCase):
    def test_archive_tampering_and_candidate_omission_reject(self):
        with tempfile.TemporaryDirectory() as directory:
            run=Path(directory); archive=run/'frozen-source';archive.mkdir()
            source=archive/'oracle.py';source.write_text('# synthetic oracle fixture\n')
            protocol=archive/'docs/inspiration/test.protocol.json';protocol.parent.mkdir(parents=True)
            protocol.write_text('{}\n')
            candidates={kind:dict(parameters=ResponseParameters(kind,parameter=value).to_dict())
                        for kind,value in (('level-only',0.),('empirical-tilt',0.),('contact-pulse',-4.))}
            frozen=dict(protocol={'version':'test'},protocol_sha256=sha256(protocol.read_bytes()).hexdigest(),
                        code_sha256={'oracle.py':sha256(source.read_bytes()).hexdigest()},
                        fit=dict(all_candidates_frozen=True,candidates=candidates))
            expected=frozen_digest(frozen);frozen['freeze_sha256']=expected
            (run/'fit.freeze.json').write_text(json.dumps(frozen))
            self.assertEqual(verify_archive(run,expected)['freeze_sha256'],expected)
            source.write_text('# changed\n')
            with self.assertRaisesRegex(ValueError,'Archived source changed'): verify_archive(run,expected)
            source.write_text('# synthetic oracle fixture\n')
            (archive/'extra.py').write_text('# unverified executable dependency\n')
            with self.assertRaisesRegex(ValueError,'Unexpected executable'): verify_archive(run,expected)
            del frozen['fit']['candidates']['empirical-tilt']
            (run/'fit.freeze.json').write_text(json.dumps(frozen))
            with self.assertRaisesRegex(ValueError,'Frozen evidence changed'): verify_archive(run,expected)


if __name__=='__main__': unittest.main()
