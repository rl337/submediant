"""Shared phrase tags resolve into deterministic strike controls, never new notes."""
from dataclasses import replace
import unittest

from submediant.mallet_performance import (MalletScore,ScoredMalletStrike,MalletRole,
    MalletPerformer,MalletExpressionOptions,mallet_score_from_dict)
from submediant.phrase_directions import BeatClock,DirectionProfile,PhraseDirection,PerformanceMode



def strike(id_,beat,pitch=76,part='xylo',velocity=.66):
    return ScoredMalletStrike(id_,part,beat,.1,pitch,velocity,MalletRole.MELODY)


class MalletPerformanceTests(unittest.TestCase):
    def performer(self): return MalletPerformer(MalletExpressionOptions())

    def test_authored_motif_preserves_double_stop_tie_and_sixteenths(self):
        raw = {
            'format': 'submediant.mallet-arrangement', 'version': 1,
            'title': 'Three Corners (original test motif)', 'part': 'xylo',
            'tempoBpm': 112, 'melodyVelocity': .66, 'supportVelocity': .4,
            'motifs': {
                'opening': [{'sourceBar': 1, 'events': [
                    [0, 1.5, [69, 76]], [2.25, .25, [82]], [2.5, .25, [74]],
                ]}],
                'ending': [{'sourceBar': None, 'events': [[1, .75, [71]]]}],
            },
            'form': [{'id': 'a', 'motif': 'opening'}, {'id': 'b', 'motif': 'ending'}],
        }
        score = mallet_score_from_dict(raw)
        self.assertEqual(score.beats, 8)
        self.assertEqual(sorted((n.beat, n.pitch, n.duration_beats)
                                for n in score.strikes),
                         [(0, 69, 1.5), (0, 76, 1.5), (2.25, 82, .25),
                          (2.5, 74, .25), (5, 71, .75)])
        self.assertEqual({n.source_bar for n in score.strikes if n.beat < 4}, {1})
        self.assertIsNone(score.strikes[-1].source_bar)

    def test_normal_zero_weight_and_nonexpressive_preserve_authored_controls(self):
        base = MalletScore('Study',120,4,(strike('a',0,velocity=.44),strike('b',1,velocity=.77)))
        directed = replace(base, phrases=(PhraseDirection('p',DirectionProfile.GOAT,0,4,('xylo',),0,0),))
        performer = self.performer()
        for mode in PerformanceMode:
            a = performer.resolve(base,mode); b = performer.resolve(directed,mode)
            self.assertEqual(a.strikes,b.strikes)
        full = replace(directed,phrases=(replace(directed.phrases[0],intensity=1),))
        neutral = performer.resolve(full,PerformanceMode.NON_EXPRESSIVE)
        self.assertEqual([s.amplitude_milli for s in neutral.strikes],[440,770])
        self.assertTrue(all(s.brightness_tenths_db == 0 for s in neutral.strikes))
        self.assertEqual(neutral.trace[0].status,'suppressed')
        self.assertEqual(full.strikes,base.strikes)

    def test_half_open_frame_scopes_ramps_targeting_and_tuple_order(self):
        notes = (strike('before',.5),strike('start',1),strike('ramp',1.25),strike('middle',2),
                 strike('late',2.75),strike('stop',3),strike('other',2,pitch=79,part='other'))
        phrase = PhraseDirection('p',DirectionProfile.AWKWARD,1,3,('xylo',),1,.5)
        score = MalletScore('Scoped',120,4,notes,(phrase,))
        actual = self.performer().resolve(score)
        by_id = {s.authored.id:s for s in actual.strikes}
        for id_ in ('before','start','stop','other'):
            self.assertEqual(by_id[id_].amplitude_milli,660)
            self.assertEqual(by_id[id_].brightness_tenths_db,0)
        self.assertLess(by_id['middle'].amplitude_milli,by_id['ramp'].amplitude_milli)
        self.assertEqual(by_id['middle'].brightness_tenths_db,-25)
        reordered = self.performer().resolve(replace(score,strikes=tuple(reversed(notes))))
        self.assertEqual(actual.strikes,reordered.strikes)
        self.assertEqual([(s.authored,s.frame) for s in actual.strikes],
                         [(s,BeatClock(120).frame(s.beat)) for s in sorted(notes,key=lambda s:(s.beat,s.id))])

    def test_overlap_targets_counts_and_velocity_fail_before_synthesis(self):
        base = MalletScore('Valid',120,4,(strike('a',0),))
        phrase = PhraseDirection('p',DirectionProfile.GOAT,0,3,('xylo',),1,0)
        invalid = [lambda:replace(base,strikes=(strike('a',0),strike('b',0,77),strike('c',0,79))),
                   lambda:replace(base,phrases=(replace(phrase,parts=('missing',)),)),
                   lambda:replace(base,phrases=(phrase,replace(phrase,id='q',start_beat=1,end_beat=4))),
                   lambda:replace(base,strikes=(strike('a',0),strike('a',1))),
                   lambda:replace(base,strikes=(strike('a',0),strike('b',0))),
                   lambda:ScoredMalletStrike('x','xylo',0,1,True,.5,MalletRole.MELODY)]
        for build in invalid:
            with self.assertRaises(ValueError): build()
        too_loud = replace(base,strikes=(strike('loud',0,velocity=1),))
        with self.assertRaisesRegex(ValueError,'headroom'):
            self.performer().resolve(too_loud,PerformanceMode.GOAT)

    def test_local_direction_blends_from_global_baseline_without_adding_notes(self):
        note = strike('a',2)
        phrase = PhraseDirection('p',DirectionProfile.AWKWARD,0,4,('xylo',),1,0)
        base = MalletScore('Blend',120,4,(note,))
        full = self.performer().resolve(replace(base,phrases=(phrase,)),PerformanceMode.GOAT).strikes[0]
        local = self.performer().resolve(replace(base,phrases=(phrase,))).strikes[0]
        self.assertEqual(full,local)
        half = self.performer().resolve(replace(base,phrases=(replace(phrase,intensity=.5),)),PerformanceMode.GOAT).strikes[0]
        unmarked = self.performer().resolve(base,PerformanceMode.GOAT).strikes[0]
        self.assertLess(full.amplitude_milli,half.amplitude_milli)
        self.assertLess(half.amplitude_milli,unmarked.amplitude_milli)

    def test_quantized_phrase_spans_and_resolved_records_remain_validated(self):
        from dataclasses import FrozenInstanceError
        from submediant.mallet_performance import ResolvedMalletStrike
        base = MalletScore('Valid',120,4,(strike('a',0),))
        tiny = PhraseDirection('tiny',DirectionProfile.GOAT,0,.000001,('xylo',),1,0)
        with self.assertRaisesRegex(ValueError,'quantization'): replace(base,phrases=(tiny,))
        result = self.performer().resolve(base)
        values = list(result.strikes); copied = replace(result,strikes=values); values.clear()
        self.assertEqual(len(copied.strikes),1)
        with self.assertRaises(FrozenInstanceError): copied.strikes[0].amplitude_milli = 0
        with self.assertRaises(ValueError): ResolvedMalletStrike(base.strikes[0],0,True,0)
        with self.assertRaises(ValueError): replace(result,strikes=(replace(result.strikes[0],frame=1),))
        phrase = PhraseDirection('tiny-ramp',DirectionProfile.GOAT,0,4,('xylo',),1,.000001)
        tiny_ramp = self.performer().resolve(replace(base,phrases=(phrase,)))
        zero_ramp = self.performer().resolve(replace(base,phrases=(replace(phrase,ramp_beats=0),)))
        self.assertEqual(tiny_ramp.strikes,zero_ramp.strikes)
        # Three nearby attacks can collapse to one frame even on just two bars.
        with self.assertRaisesRegex(ValueError,'two simultaneous'):
            replace(base,strikes=(strike('a',0),strike('b',.000001,77),strike('c',.000002)))


if __name__ == '__main__': unittest.main()
