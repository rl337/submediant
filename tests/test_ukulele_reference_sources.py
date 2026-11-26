"""Protect recording grouping and bounded archive imports before audio access."""
import io
import unittest
import zipfile
import tempfile
import json
from pathlib import Path
from unittest.mock import patch,MagicMock
from scripts.ukulele_reference_sources import classify,zip_inventory,Links
from scripts import ukulele_reference_sources as sources


class UkuleleReferenceSourceTests(unittest.TestCase):
    def test_microphones_and_retakes_stay_in_same_note_group(self):
        titles=('Ukulele Old _ OS_ G Fret 1 NT5 L_12Fret R_Soundhole',
            'Ukulele Old _ OS_ G Fret 1 take2 ZoomH5XY')
        values=[classify(t) for t in titles]
        self.assertEqual(values[0]['group'],values[1]['group'])
        self.assertEqual(values[0]['midi'],68)
        self.assertNotEqual(values[0]['group'],classify('Ukulele OS_ G Fret 1 ZoomH5XY')['group'])
        self.assertFalse(classify('Ukulele OS_ A Fret 13 ZoomH5XY')['nativeSupported'])

    def test_no_pitch_invented_for_chords_or_noise(self):
        for title in ('Ukulele Chord _ G5 ZoomH5XY','Screaching F# Ukulele'):
            with self.subTest(title=title):self.assertNotIn('midi',classify(title))

    def test_html_entities_and_full_titles_preserved(self):
        parser=Links();parser.feed('<meta name="twitter:description" content="&quot;uke&quot;"><a href="/x">A <b>Fret 12</b></a>')
        self.assertEqual(parser.meta['twitter:description'],'"uke"')
        self.assertEqual(parser.links,[('/x','A Fret 12')])

    def test_archive_preflight_rejects_traversal_duplicates_and_unknown_ids(self):
        cases=(('../726658__uke.wav',),('folder\\..\\726658__uke.wav',),
            ('726658__a.wav','726658__b.wav'),('99__uke.wav',),('uke.wav',))
        for names in cases:
            with self.subTest(names=names):
                stream=io.BytesIO()
                with zipfile.ZipFile(stream,'w') as archive:
                    for name in names:archive.writestr(name,b'not decoded')
                with zipfile.ZipFile(stream) as archive:
                    with self.assertRaises(ValueError):zip_inventory(archive,{726658})

    def test_known_original_inventory_does_not_decode(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as archive:archive.writestr('pack/726658__uke.wav',b'header not needed at acquisition')
        with zipfile.ZipFile(stream) as archive:
            rows=zip_inventory(archive,{726658});self.assertEqual(rows[0][1:],(726658,'wav'))


    def test_oversize_encrypted_and_unsupported_members_fail_preflight(self):
        for field,value in (('file_size',192000001),('flag_bits',1),('compress_type',zipfile.ZIP_BZIP2)):
            with self.subTest(field=field):
                entry=zipfile.ZipInfo('726658__uke.wav');entry.file_size=1;setattr(entry,field,value)
                archive=MagicMock();archive.infolist.return_value=[entry]
                with self.assertRaises(ValueError):zip_inventory(archive,{726658})
                archive.open.assert_not_called()

    def fixture(self,root):
        output=root/'build';output.mkdir();archive=root/'original.zip'
        with zipfile.ZipFile(archive,'w') as target:target.writestr('726658__uke.wav',b'original bytes')
        (output/'freesound-metadata.json').write_text(json.dumps(dict(records=[dict(id=726658,cc0=True,
            originalDownloadUrls=['https://freesound.org/people/Sadiquecat/sounds/726658/download/726658__uke.wav'])])))
        return output,archive

    def test_successful_import_is_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);output,archive=self.fixture(root)
            with patch.object(sources,'DATA',root/'data'),patch.object(sources,'OUTPUT',output):
                sources.import_pack(archive)
                with self.assertRaisesRegex(ValueError,'already frozen'):sources.import_pack(archive)
            self.assertEqual((root/'data/originals-import/726658.wav').read_bytes(),b'original bytes')
            self.assertEqual(json.loads((output/'freesound-originals.json').read_text())['missingIds'],[])

    def test_interruption_publishes_no_manifest_and_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);output,archive=self.fixture(root)
            with patch.object(sources,'DATA',root/'data'),patch.object(sources,'OUTPUT',output):
                with patch.object(sources,'copy_member',side_effect=KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):sources.import_pack(archive)
                self.assertFalse((output/'freesound-originals.json').exists())
                failed=root/'data/originals-import/FAILED.json';before=failed.read_bytes()
                with self.assertRaises(FileExistsError):sources.import_pack(archive)
                self.assertEqual(failed.read_bytes(),before)

    def test_actual_decompression_bound_prevents_file_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            destination=Path(directory)/'note.wav';entry=zipfile.ZipInfo('note.wav');entry.file_size=3
            archive=MagicMock();archive.open.return_value=io.BytesIO(b'too much data')
            with self.assertRaisesRegex(ValueError,'Actual decompression'):sources.copy_member(archive,entry,destination)
            self.assertFalse(destination.exists())


if __name__=='__main__':unittest.main()
