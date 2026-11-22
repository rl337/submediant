"""Imported graph variants are explicit gain derivations, not inferred notes."""
from pathlib import Path
from dataclasses import replace
import json,unittest
from submediant.timeline_directions import TimelineDirections,TimelineDirectionCompiler
from submediant.family_expression import ExpressionEvaluator,FamilyExpressionOptions,ExpressionFamily
from submediant.phrase_directions import PerformanceMode
from submediant.sequence_execution import SequenceRenderer,SequenceMixer
from submediant.studio_instruments import RecipeRenderer,GraphInstrument,PcmInstrument,CompositeInstrument,InstrumentRack,GraphEffect
from submediant.song_model import SongData
ROOT=Path(__file__).resolve().parents[1]

def renderer():
    r=RecipeRenderer();return SequenceRenderer(InstrumentRack(GraphInstrument(r),PcmInstrument(),CompositeInstrument(),r),GraphEffect(r),SequenceMixer())

class TimelineDirectionTests(unittest.TestCase):
    def source(self):
        from test_audio_trace import sequence_fixture
        return SongData.from_dict(sequence_fixture()[0])
    def document(self,s):
        refs=sorted({(e.source.bus.value,e.source.bundle,e.source.asset) for e in s.events})
        return dict(format='submediant.timeline-directions',version=1,sourceSha256=__import__('hashlib').sha256(s.provenance).hexdigest(),groups=[dict(id='chip',family='chip',sources=[dict(bus=a,bundle=b,root=c) for a,b,c in refs])],phrases=[dict(id='awk',profile='awkward-v1',startFrame=0,endFrame=s.output_frames,parts=['chip'],intensity=1,rampFrames=0)])
    def test_fresh_pin_only_gain_changes_and_deterministic_replay(self):
        s=self.source();r=renderer();d=TimelineDirections.from_dict(self.document(s));c=TimelineDirectionCompiler(ExpressionEvaluator(FamilyExpressionOptions()),r)
        result=c.compile(s,d);again=c.compile(s,d)
        self.assertEqual(result.song.to_wire(),again.song.to_wire());self.assertNotEqual(result.song.expected_wav_sha256,s.expected_wav_sha256)
        self.assertEqual(result.song.bundles,s.bundles);self.assertEqual(result.song.room,s.room)
        for original,derived in zip(s.events,result.song.events):
            a=original.to_wire();b=derived.to_wire();self.assertLessEqual(b['gain'],a['gain']);a.pop('gain');b.pop('gain');self.assertEqual(a,b)
        self.assertEqual(r.render(SongData.from_json(json.dumps(result.song.to_wire()))),result.wav)
        unchanged=c.compile(s,d,PerformanceMode.NON_EXPRESSIVE);self.assertEqual(unchanged.song.expected_wav_sha256,s.expected_wav_sha256);self.assertEqual(unchanged.wav,r.render(s))
        self.assertEqual(s.expected_wav_sha256,self.source().expected_wav_sha256)
    def test_distinct_candidates_fractional_milli_zero_and_wrong_pins(self):
        from hashlib import sha256
        from test_audio_trace import sequence_fixture
        raw=sequence_fixture()[0];raw['events'][0].update(gainMode='milli',gain=250.5);raw['events'][1]['gain']=0;raw['expectedWavSha256']='0'*64
        r=renderer();draft=SongData.from_dict(raw)
        with self.assertRaisesRegex(ValueError,'SHA-256'):r.render(draft)
        wav=r.render_candidate(draft);raw['expectedWavSha256']=sha256(wav).hexdigest();source=SongData.from_dict(raw)
        with self.assertRaisesRegex(ValueError,'unpinned'):r.render_candidate(source)
        doc=self.document(source);compiler=TimelineDirectionCompiler(ExpressionEvaluator(FamilyExpressionOptions()),r)
        a=compiler.compile(source,TimelineDirections.from_dict(doc));doc['phrases'][0]['profile']='goat-v1';b=compiler.compile(source,TimelineDirections.from_dict(doc));self.assertNotEqual(a.wav,b.wav)
        self.assertEqual(a.song.events[0].to_wire()['gainMode'],'milli');self.assertEqual(a.song.events[1].gain.value,0)
        expected=source.events[0].gain.value*ExpressionEvaluator(FamilyExpressionOptions()).factor(ExpressionFamily.CHIP,source.events[0].offset_frames,0,(TimelineDirections.from_dict(self.document(source)).phrases[0].direction,),PerformanceMode.NORMAL)
        self.assertEqual(a.song.events[0].gain.value,expected)
        corrupt=source.to_wire();corrupt['expectedWavSha256']='f'*64;bad=SongData.from_dict(corrupt)
        with self.assertRaisesRegex(ValueError,'SHA-256'):compiler.compile(bad,TimelineDirections.from_dict(self.document(bad)))
        negative=source.to_wire();negative['events'][0]['gain']=-1
        with self.assertRaises(ValueError):SongData.from_dict(negative)

    def test_mapping_scope_and_source_validation(self):
        s=self.source();raw=self.document(s)
        for kind in ('missing','duplicate','overlap','source','range','unknown'):
            x=json.loads(json.dumps(raw))
            if kind=='missing':x['groups'][0]['sources'].pop()
            if kind=='duplicate':x['groups'].append(dict(x['groups'][0],id='other'))
            if kind=='overlap':x['phrases'].append(dict(x['phrases'][0],id='other'))
            if kind=='source':x['sourceSha256']='0'*64
            if kind=='range':x['phrases'][0]['endFrame']=s.output_frames+1
            if kind=='unknown':x['phrases'][0]['parts']=['missing']
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                d=TimelineDirections.from_dict(x);d.validate_for(s)
    def test_native_ratio_and_milli_rounding_is_retained(self):
        s=self.source();raw=self.document(s);raw['phrases'][0]['intensity']=0
        c=TimelineDirectionCompiler(ExpressionEvaluator(FamilyExpressionOptions()),renderer());a=c.compile(s,TimelineDirections.from_dict(raw));self.assertEqual(a.song.events,s.events);self.assertEqual(a.wav,renderer().render(s))

if __name__=='__main__':unittest.main()
