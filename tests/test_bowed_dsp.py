"""Bowed continuity, bounded state, passive resonance and partition invariance."""
from dataclasses import replace
import unittest
import numpy as np
from submediant.bowed_dsp import *
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import *
from submediant.phrase_directions import BeatClock


def performed(notes,definition=None):return BowedPerformer(BowedInterpretationOptions()).resolve(definition or CelloDefinition('c','Cello'),notes,(),BeatClock(120))

def blocks(voice,notes,frames,size):
    pieces=list(voice.audio_blocks(notes,{},frames,BlockOptions(size)))
    return {p:np.concatenate([r.outputs[p] for r in pieces]) for p in pieces[0].outputs}

class BowedDspTests(unittest.TestCase):
    def test_string_phase_and_noise_are_partition_invariant(self):
        d=CelloDefinition('c','Cello');notes=performed((BowedNote('a',0,2100,50,.5,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),BowedNote('b',2100,2600,53,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR))))
        expected=blocks(BowedStringAudio(d,d.strings[1]),notes,6000,6000)
        for size in (1,127,2048,4093):
            actual=blocks(BowedStringAudio(d,d.strings[1]),notes,6000,size)
            for port in actual:np.testing.assert_array_equal(actual[port],expected[port])
        self.assertTrue(np.any(expected['out'][2080:2120]));self.assertFalse(np.any(expected['out'][4700:]))
    def test_body_is_passive_persistent_and_bite_is_not_its_source(self):
        d=CelloDefinition('c','Cello');body=PassiveBowedBody(d);state=body.block_state((),4800)
        np.testing.assert_array_equal(body.apply(np.zeros(2000),state),0)
        t=np.arange(2400)/RATE;drive=np.sin(2*np.pi*220*t)
        first=body.apply(drive,state);tail=body.apply(np.zeros(4800),state)
        self.assertGreater(np.max(abs(first)),.01);self.assertGreater(np.max(abs(tail)),.001)
        whole=PassiveBowedBody(d).process((),{'in':np.r_[drive,np.zeros(4800)]},7200).outputs['out']
        np.testing.assert_array_equal(np.r_[first,tail],whole)
        edges=[(c.source.child,c.source.port,c.target.child) for c in d.component.connections]
        self.assertIn(('strings','pitched','body'),edges);self.assertNotIn(('strings','bite','body'),edges)
    def test_crossing_and_reversal_do_not_force_a_silent_handoff(self):
        d=CelloDefinition('c','Cello')
        notes=performed((BowedNote('a',0,2400,50,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),BowedNote('b',2400,2400,57,.6,'m',bow=BowTechnique(string='string-3',stroke='s',style=BowStyle.SLUR))))
        self.assertTrue(notes[1].crossing_from)
        waves=[blocks(BowedStringAudio(d,s),notes,5000,127)['pitched'] for s in d.strings]
        total=sum(waves)
        self.assertGreater(np.sqrt(np.mean(total[2350:2450]**2)),.005)
    def test_unresolved_notes_fail_before_synthesis(self):
        d=CelloDefinition('c','Cello')
        with self.assertRaisesRegex(ValueError,'interpreter'): BowedStringAudio(d,d.strings[0]).process((Note('n',0,100,38,.5,'m'),),{},100)

    def test_outgoing_controls_survive_quiet_incoming_note(self):
        from submediant.performance_model import BendPoint
        d=CelloDefinition('c','Cello');samples=[]
        for incoming in (.1,.9):
            a=BowedNote('a',0,2400,50,.9,'m',bends=(BendPoint(0,.2),),bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR,color=-3))
            b=BowedNote('b',2400,2400,50,incoming,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR))
            values=blocks(BowedStringAudio(d,d.strings[1]),performed((a,b)),5000,127)
            samples.append(values['pitched'][2400])
        self.assertEqual(*samples)
    def test_profile_freezes_nested_source_pins_and_rejects_bad_knots(self):
        from submediant.bowed_equipment import CELLO_PROFILE
        for knots in (tuple(range(-13,0)),tuple(range(1,13))+(float('inf'),)):
            with self.subTest(knots=knots),self.assertRaises(ValueError):replace(CELLO_PROFILE,knots=knots)
        pins=[['source','a'*64]];profile=replace(CELLO_PROFILE,source_pins=pins);pins[0][1]='b'*64
        self.assertEqual(profile.source_pins,(('source','a'*64),))

    def test_outgoing_editorial_color_stops_at_phrase_boundary(self):
        from submediant.phrase_directions import PhraseDirection,DirectionProfile
        d=CelloDefinition('c','Cello');notes=(BowedNote('a',0,2400,50,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),BowedNote('b',2400,2400,50,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)))
        options=BowedInterpretationOptions(tuple(replace(v,pressure_delta=0,color_delta=-6,roughness=0,vibrato_depth=0,bloom=0) if v.profile is DirectionProfile.AWKWARD else v for v in BowedInterpretationOptions().directions))
        performer=BowedPerformer(options);phrase=PhraseDirection('before',DirectionProfile.AWKWARD,0,.2,('part',),1,0)
        values=[]
        for phrases in ((),(phrase,)):
            resolved=performer.resolve(d,notes,phrases,BeatClock(120));values.append(blocks(BowedStringAudio(d,d.strings[1]),resolved,5000,127)['pitched'])
        self.assertFalse(np.array_equal(values[0][:2400],values[1][:2400]))
        np.testing.assert_array_equal(values[0][2400:],values[1][2400:])

    def test_explicit_bend_and_vibrato_override_derived_pitch_only(self):
        from submediant.performance_model import BendPoint
        from submediant.phrase_directions import PhraseDirection,DirectionProfile
        d=CelloDefinition('c','Cello')
        options=BowedInterpretationOptions(tuple(replace(v,pressure_delta=0,color_delta=0,roughness=0,bloom=0,vibrato_depth=20) if v.profile is DirectionProfile.AWKWARD else v for v in BowedInterpretationOptions().directions))
        phrase=PhraseDirection('vibrato',DirectionProfile.AWKWARD,0,2,('part',),1,0)
        for bends,vibrato in (((BendPoint(0,.1),),None),((),Vibrato(0))):
            n=BowedNote('a',0,20000,50,.6,'m',bends=bends,bow=BowTechnique(string='string-2',vibrato=vibrato))
            outputs=[]
            for ps in ((),(phrase,)):
                notes=BowedPerformer(options).resolve(d,(n,),ps,BeatClock(120));outputs.append(blocks(BowedStringAudio(d,d.strings[1]),notes,21000,2048)['pitched'])
            np.testing.assert_array_equal(*outputs)
    def test_maximum_body_ring_cutoff_is_negligible(self):
        from submediant.bowed_equipment import BodyMode
        d=CelloDefinition('c','Cello',body_gain=1)
        profile=replace(d.profile,modes=tuple(BodyMode(98+i*41,.65,1) for i in range(16)))
        d=replace(d,profile=profile);frames=round(1.3*RATE)
        drive=np.zeros(frames);drive[0]=1
        values=PassiveBowedBody(d).process((),{'in':drive},frames).outputs['out']
        self.assertTrue(np.isfinite(values).all())
        self.assertLess(np.max(abs(values[-240:])),1/65536)

    def test_modulated_handoff_and_pizzicato_are_partition_invariant(self):
        from submediant.performance_model import BendPoint
        from submediant.phrase_directions import PhraseDirection,DirectionProfile
        d=CelloDefinition('c','Cello',color=7)
        notes=(BowedNote('a',0,3000,50,.7,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR,color=-2,vibrato=Vibrato(8,5.1,.1))),
               BowedNote('b',3000,2500,53,.3,'m',bends=(BendPoint(0,-.2),BendPoint(1000,0)),bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),
               BowedNote('pizz',6000,2400,55,.6,'m',bow=BowTechnique(string='string-2',excitation=Excitation.PIZZICATO)))
        phrase=PhraseDirection('scope',DirectionProfile.AWKWARD,0,.45,('part',),.8,.02)
        resolved=BowedPerformer(BowedInterpretationOptions()).resolve(d,notes,(phrase,),BeatClock(120))
        expected=blocks(BowedStringAudio(d,d.strings[1]),resolved,12000,12000)
        for size in (127,2048,4093):
            actual=blocks(BowedStringAudio(d,d.strings[1]),resolved,12000,size)
            for port in actual:np.testing.assert_array_equal(actual[port],expected[port])
