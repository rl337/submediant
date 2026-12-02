"""Musical inventory, immutable preview selection and native retained projections."""
import json,sys,tempfile,unittest,wave
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from render_purpose_gallery import CASES,ASSETS,NativeObservationSignal,verify_authored
from purpose_gallery_verification import verify_concatenated_pcm


class PurposeGalleryTests(unittest.TestCase):
    def test_role_counts_and_complete_shared_room_relationships(self):
        self.assertEqual(len(CASES),5) # Plus the reused Cedar instrument study.
        for case in CASES:
            with self.subTest(case=case.id):
                path=ASSETS/('small' if case.id=='comparison' else case.id)
                song=json.loads((path/'song.json').read_text());binding=json.loads((path/'binding.json').read_text());studio=json.loads((path/'studio.json').read_text())
                self.assertEqual(len(song['parts']),case.participants);self.assertEqual(len(binding['assignments']),case.participants)
                self.assertEqual({a['part'] for a in binding['assignments']},{p['id'] for p in song['parts']})
                emitters={tuple(e['source']) for e in studio['emitters']};mics=[d for d in studio['devices'] if d['kind']=='microphone']
                self.assertEqual(len(mics),case.participants)
                for mic in mics:self.assertEqual({tuple(a['source']) for a in mic['arrivals']},emitters)
                self.assertTrue(all(any(p.get(k) for k in ('notes','strums','events')) for p in song['parts']))
    def test_opening_previews_preserve_selected_original_events_and_releases(self):
        original=json.loads((ROOT/'examples/performance/session-ensemble.song.json').read_text())
        for case in ('medium','large'):
            preview=json.loads((ASSETS/case/'song.json').read_text())
            for part in original['parts']:
                actual=next(p for p in preview['parts'] if p['id']==part['id'])
                for key in ('notes','strums','events'):
                    if key in part:
                        selected=[e for e in part[key] if e.get('startFrame',e.get('frame',0))<480000]
                        self.assertEqual(actual[key],selected)
    def test_sextet_supporting_parts_follow_original_beat_grid(self):
        song=json.loads((ASSETS/'large/song.json').read_text())
        for part,phase in (('uke',7500),('marimba',0)):
            notes=next(p['notes'] for p in song['parts'] if p['id']==part)
            self.assertGreater(len(notes),10);self.assertTrue(all(n['startFrame']%15000==phase for n in notes))
    def test_native_projection_reads_bounded_windows_and_preserves_lifetime(self):
        class Source:
            closed=False
            def __len__(self):
                if self.closed:raise ValueError('closed')
                return 130000
            def __getitem__(self,key):
                self.last=(key.start,key.stop)
                if self.closed:raise ValueError('closed')
                return np.arange(key.start,key.stop,dtype=float)
        source=Source();signal=NativeObservationSignal(source)
        np.testing.assert_array_equal(signal[9:12],[9,10,11]);self.assertEqual(source.last,(9,12))
        self.assertEqual([len(c) for c in signal.iter_chunks()],[65536,64464]);self.assertEqual(len(signal[140000:150000]),0)
        source.closed=True
        with self.assertRaises(ValueError):len(signal)
    def test_comparison_pcm_checks_both_complete_master_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def save(name,samples):
                path=root/name
                with wave.open(str(path),'wb') as stream:stream.setparams((2,2,24000,0,'NONE','not compressed'));stream.writeframes(np.asarray(samples,dtype='<i2').tobytes())
                return path
            a=save('a.wav',[1,2,3,4]);b=save('b.wav',[5,6,7,8]);good=save('good.wav',[1,2,3,4,5,6,7,8]);bad=save('bad.wav',[1,2,3,4,5,6,7,9])
            verify_concatenated_pcm(good,(a,b))
            with self.assertRaisesRegex(ValueError,'changed'):verify_concatenated_pcm(bad,(a,b))
    def test_changed_authored_input_is_rejected_before_native_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);(path/'solo').mkdir();(path/'solo/recording.json').write_text(json.dumps(dict(authoredInputs={'examples/performance/purpose-gallery/solo/song.json':'0'*64})))
            with self.assertRaisesRegex(ValueError,'inputs changed'):verify_authored(CASES[0],path)

    def test_playback_verifier_rejects_a_different_same_length_tune(self):
        from purpose_gallery_verification import invoke,verify_playback
        ffmpeg=ROOT/'build/recording-tools/ffmpeg'
        if not ffmpeg.exists():self.skipTest('Explicitly qualified local AAC encoder unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);t=np.arange(24000)/24000
            for name,hz in (('reference',440),('other',660)):
                values=(np.sin(2*np.pi*hz*t)*5000).astype('<i2');pcm=np.column_stack((values,values)).tobytes()
                with wave.open(str(path/(name+'.wav')),'wb') as stream:stream.setparams((2,2,24000,0,'NONE','not compressed'));stream.writeframes(pcm)
                invoke(str(ffmpeg),['-y','-i',path/(name+'.wav'),'-c:a','aac','-b:a','192k',path/(name+'.m4a')])
            verify_playback(str(ffmpeg),path/'reference.m4a',path/'reference.wav',path)
            with self.assertRaisesRegex(ValueError,'does not match'):verify_playback(str(ffmpeg),path/'other.m4a',path/'reference.wav',path)
