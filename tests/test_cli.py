import gzip
import hashlib
from pathlib import Path
import tempfile
import unittest

from submediant.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "black-canal.sequence.json.gz"
PIN = "8313b11630140815cc5dd1d89421172ef4560165c56afaacd11e107e9d911375"


class CLITests(unittest.TestCase):
    def test_black_canal_conforms(self):
        with tempfile.TemporaryDirectory() as directory:
            sequence = Path(directory) / "sequence.json"
            out = Path(directory) / "Black Canal.wav"
            sequence.write_bytes(gzip.decompress(FIXTURE.read_bytes()))
            self.assertEqual(main(["audio", str(sequence), str(out)]), 0)
            self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(), PIN)
