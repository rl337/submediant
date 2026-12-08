"""Source mapping, explicit attack limits and honest fourth-mode match statuses."""
import json
from pathlib import Path
import tempfile
from hashlib import sha256
import unittest
from unittest.mock import patch
from scripts import marimba_validation_study as study
from submediant.performance_model import MusicalSong


class MarimbaValidationTests(unittest.TestCase):
    def test_fourth_mode_missing_competing_and_shared_peak_policy(self):
        def peak(hz,db):return dict(hz=hz,relative_db=db)
        p=peak(2000.,-30)
        self.assertEqual(study.fourth_match(2000.,dict(stable=[],early=[]))['status'],'not-observed')
        row=dict(stable=[p],early=[p]);a=study.fourth_match(2000.,row);b=study.fourth_match(2010.,row)
        self.assertEqual(a['selected_hz'],b['selected_hz'])
        self.assertEqual(a['status'],'candidate-match-not-mode-identification')
        row=dict(stable=[p,peak(2030.,-32)],early=[p,peak(2030.,-32)])
        self.assertEqual(study.fourth_match(2000.,row)['status'],'ambiguous')
        row=dict(stable=[p],early=[p,peak(2005.,-40)])
        self.assertEqual(study.fourth_match(2000.,row)['status'],'ambiguous')

    def test_arrangement_has_explicit_source_mapping_and_at_most_two_attacks(self):
        data=json.loads(study.HARMONY.read_text())
        self.assertEqual(len(data['bars']),16)
        self.assertEqual(data['bars'][0],[49,56,61,64,68])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);score=root/'source.ly';score.write_bytes(b'test source gate')
            data['sourceSha256']=sha256(score.read_bytes()).hexdigest();harmony=root/'harmony.json';harmony.write_text(json.dumps(data))
            with patch.object(study,'OUTPUT',root),patch.object(study,'HARMONY',harmony),patch.object(study,'SCORE_PATH',score):study.arrange()
            song=MusicalSong.load(root/'marimba-arrangement.json');counts={}
            for n in song.parts[0].notes:
                counts.setdefault(n.start_frame,[]).append(n.pitch)
                self.assertTrue(48<=n.pitch<=71)
            self.assertTrue(all(len(ps)<=2 and len(set(ps))==len(ps) for ps in counts.values()))
            provenance=json.loads((root/'arrangement-provenance.json').read_text())
            self.assertEqual([r['sourceBar'] for r in provenance['barMapping'][:16]],list(range(1,17)))
            self.assertTrue(all(r['sourceBar'] is None for r in provenance['barMapping'][16:]))
            self.assertEqual(song.duration_frames,round(80*60/84*24000))
            MusicalSong.load(root/'diagnostic-score.json')


if __name__=='__main__':unittest.main()
