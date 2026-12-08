import hashlib
from pathlib import Path
import tempfile
import unittest

from submediant.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "zigzag-fill.sequence.json"
PIN = "b0fb2336e6922b913a0507300db3f388fea7839215927a625242337ad6c74a4a"


class CLITests(unittest.TestCase):
    def test_original_score_conforms(self):
        with tempfile.TemporaryDirectory() as directory:
            sequence = Path(directory) / "sequence.json"
            out = Path(directory) / "Zigzag Fill.wav"
            sequence.write_bytes(FIXTURE.read_bytes())
            self.assertEqual(main(["audio", str(sequence), str(out)]), 0)
            self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(), PIN)
