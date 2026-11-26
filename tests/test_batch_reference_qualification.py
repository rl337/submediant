import unittest,tempfile,wave,json
from pathlib import Path
from unittest.mock import patch
from hashlib import sha1
import numpy as np
from scripts.physics_batch_study import load_slot,bass_slots,BatchConfig
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from pyiv import get_injector

class BatchReferenceTests(unittest.TestCase):
    def test_low_bass_anchor_is_valid_builtin_scalar(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'fixture/audio/note.wav';path.parent.mkdir(parents=True)
            x=.1*np.sin(2*np.pi*41.2*np.arange(48000)/24000)
            with wave.open(str(path),'wb') as out:
                out.setnchannels(1);out.setsampwidth(4);out.setframerate(24000);out.writeframes(np.rint(x*(2**31-1)).astype('<i4').tobytes())
            raw=path.read_bytes();slot=dict(source='fixture',path='note.wav',role='train',bytes=len(raw),git_blob=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),frames=24000,pitch=28)
            with patch('scripts.physics_batch_study.DATA',root):audio,meta=load_slot(slot,dict(source_catalogs=dict(fixture={})))
            self.assertIs(type(meta['f0']),float);self.assertLess(abs(meta['f0']-41.2),.15);self.assertEqual(len(audio),24000)
            result=get_injector(BatchConfig()).inject(InstrumentTimbreAnalyzer).compare(audio,audio,sample_rate=24000,fundamental_hz=meta['f0'])
            self.assertEqual(result['predictedMinusReference']['brightness'][0]['centroidHz'],0)
    def test_steady_report_has_no_attack_or_decay_claim(self):
        analyzer=get_injector(BatchConfig()).inject(InstrumentTimbreAnalyzer)
        x=.1*np.sin(2*np.pi*220*np.arange(2048)/24000)
        report=analyzer.compare_steady(x,x,sample_rate=24000,fundamental_hz=220)
        self.assertEqual(report['attack']['status'],'unavailable');self.assertEqual(report['decay']['status'],'unavailable')
        self.assertEqual(report['reference'],report['predicted'])
    def test_source_octave_correction_precedes_role_registration(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);metadata=root/'growlybass/metadata';metadata.mkdir(parents=True);text=[];files=[]
            keys=(40,42,45,48,51,54,57,63)
            for key in keys:
                text.append(f'<group>\npitch_keycenter={key}\n')
                for take in (1,2):
                    name=f'sustain/n{key}_f_rr{take}.wav';text.append(f'<region>\nsample={name}\n');files.append(dict(path=name,bytes=1,git_blob='a'*40))
            (metadata/'growlybass_clean.sfz').write_text(''.join(text))
            with patch('scripts.physics_batch_study.DATA',root),patch('scripts.physics_batch_study.catalog',return_value=dict(files=files)):
                rows=bass_slots('growlybass')
            self.assertEqual(sorted({r['pitch'] for r in rows}),[k-12 for k in keys]);self.assertTrue(all(r['source_mapping_key']==r['pitch']+12 for r in rows))
            for pitch in {r['pitch'] for r in rows}:self.assertEqual(len({r['role'] for r in rows if r['pitch']==pitch}),1)

if __name__=='__main__':unittest.main()
