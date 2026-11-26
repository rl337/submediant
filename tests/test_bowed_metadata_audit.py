"""Metadata field retention and sample-payload skipping."""
import unittest,tempfile,io,struct
from pathlib import Path
from unittest.mock import patch
from scripts.bowed_metadata_audit import TableRows,field_inventory,embedded_chunks

class BowedMetadataAuditTests(unittest.TestCase):
    def test_vertical_multiline_personnel_do_not_shift_fields(self):
        parser=TableRows();parser.feed('<table><tr><td><p>Technicians</p><p>Distance</p><p>Format</p></td><td><p>A<br>B<br>C</p><p>5 feet</p><p>24-bit,44.1 kHz</p></td></tr></table>')
        labels=parser.rows[0][0].splitlines();values=[' '.join(x.split()) for x in parser.rows[0][1].split('\x1e')]
        self.assertEqual(dict(zip(labels,values)),{'Technicians':'A B C','Distance':'5 feet','Format':'24-bit,44.1 kHz'})
    def test_unknown_fields_and_missing_values_are_visible(self):
        out=field_inventory([{'future':'x'},{'other':'y'}],{})
        self.assertEqual(out['future']['category'],'review-needed');self.assertEqual(out['future']['missing'],1)
    def test_sample_chunk_is_skipped_and_unknown_annotations_retained(self):
        payload=b'WAVEdata'+struct.pack('<I',100)+b'X'*100+b'priv'+struct.pack('<I',4)+b'bow?'
        raw=b'RIFF'+struct.pack('<I',len(payload))+payload
        class Guard(io.BytesIO):
            def read(self,n=-1):
                if self.tell()<120 and self.tell()+n>20:raise AssertionError('Sample payload read')
                return super().read(n)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'a.wav';path.write_bytes(raw)
            with patch.object(Path,'open',return_value=Guard(raw)):
                result=embedded_chunks(path)
        self.assertEqual(result['annotations'][0]['printable_strings'],['bow?'])
        self.assertFalse(result['sample_payload_decoded'])

    def test_odd_padding_repeated_chunks_and_truncation(self):
        payload=b'WAVE'+b'ANNO'+struct.pack('<I',3)+b'abc\0'+b'ANNO'+struct.pack('<I',2)+b'de'
        valid=b'RIFF'+struct.pack('<I',len(payload))+payload
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'a.wav';path.write_bytes(valid)
            self.assertEqual([x['text'] for x in embedded_chunks(path)['annotations']],['abc','de'])
            for raw in (valid[:-1],b'RIFF'+struct.pack('<I',len(payload)-2)+payload,valid[:4]+struct.pack('<I',9999)+valid[8:]):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):embedded_chunks(path)
