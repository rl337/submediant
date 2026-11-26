"""Metadata-only corpus registration checks; no network or waveform access."""
import json
from pathlib import Path
import tempfile
import unittest
from scripts.bowed_reference_sources import parse_note, role_for, register


class BowedReferenceSourcesTests(unittest.TestCase):
    def test_pitch_names(self):
        for note, midi in [('C2',36),('G3',55),('C#4',61),('Db4',61),('E7',100)]:
            with self.subTest(note=note):
                self.assertEqual(parse_note(note), midi)

    def test_pitch_groups_ignore_string_and_articulation(self):
        for pitch in range(36,101):
            roles={role_for(dict(pitch=pitch,string=s,articulation=a))
                   for s in ('C','G','D','A','E') for a in ('arco','pizz')}
            self.assertEqual(len(roles),1)
        for pitch in (62,67,69):
            self.assertEqual(role_for(dict(pitch=pitch)),'development')
        self.assertEqual(role_for(dict(pitch=60,resampled=True)),'excluded-resampled')

    def test_tinysol_roles_remain_unassigned_including_derivatives(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for source in ('iowa','tiny'):
                folder=root/source;folder.mkdir()
                (folder/'catalog.json').write_text(json.dumps(dict(rows=[
                    dict(id='test',family='cello',pitch=60,resampled=source=='tiny')
                ])))
            register(root/'iowa',root/'tiny',root/'registered')
            rows=json.loads((root/'registered/protocol.json').read_text())['rows']
            self.assertEqual([r['role'] for r in rows],['train','unassigned-source'])
            self.assertTrue(rows[1]['resampled'])
            self.assertIn('unknown',rows[1]['exposure'])
