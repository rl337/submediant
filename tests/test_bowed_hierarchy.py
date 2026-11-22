"""Real source decomposition, immutable gesture plans and typed state lifetimes."""
from dataclasses import replace
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json,tempfile,unittest
import numpy as np
from submediant.bowed_controls import *
from submediant.bowed_performance import *
from submediant.bowed_dsp import *
from submediant.bowed_equipment import CelloDefinition
from submediant.component_model import PortKind,SignalRef
from submediant.performance_model import MusicalSong,MusicalPart,PerformanceBinding,PartAssignment
from submediant.component_model import InstrumentFamily
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
ROOT=Path(__file__).resolve().parents[1]


def phrase_notes():
    return (BowedNote('a',0,2100,50,.5,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),BowedNote('b',2100,2600,53,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),BowedNote('c',4700,2000,57,.4,'m',bow=BowTechnique(string='string-3')),BowedNote('pizz',7500,800,55,.6,'m',bow=BowTechnique(string='string-3',excitation=Excitation.PIZZICATO)))


def resolve(notes,d=None,options=None):return BowedPerformer(options or BowedInterpretationOptions()).resolve(d or CelloDefinition('c','Cello'),notes,(),BeatClock(120))


class BowedHierarchyTests(unittest.TestCase):
    def test_extracted_sources_match_pre_refactor_float64_oracle(self):
        pin=json.loads((ROOT/'tests/fixtures/bowed-hierarchy-baseline.json').read_text());d=CelloDefinition('c','Cello',color=7);notes=resolve(phrase_notes(),d)
        for string in d.strings:
            voice=BowedStringAudio(d,string);self.assertEqual(set(voice.children),{'harmonic','contact','mix'})
            self.assertIsInstance(voice.children['harmonic'],HarmonicStringSource);self.assertIsInstance(voice.children['contact'],BowContactNoise)
            for port,values in voice.process(notes,{},pin['frames']).outputs.items():
                self.assertEqual(sha256(values.tobytes()).hexdigest(),pin['hashes'][string.id][port],(string.id,port))
    def test_shared_gesture_has_distinct_string_pitches_and_value_identity(self):
        color=SpectralColorCurve((ColorPoint(0,-6),ColorPoint(1,6)))
        a=BowedNote('a',0,4000,52,.6,'one',bow=BowTechnique(string='string-2',stroke='shared',color_curve=color))
        b=BowedNote('b',0,6000,57,.6,'two',bow=BowTechnique(string='string-3',stroke='shared'))
        plan=BowedPerformer(BowedInterpretationOptions()).resolve_plan(CelloDefinition('c','Cello'),(a,b),(),BeatClock(120))
        self.assertEqual(len(plan.gestures),1);self.assertEqual([n.string_event.pitch for n in plan.notes],[52,57])
        np.testing.assert_allclose(plan.notes[1].gesture.color.values(np.array([0,1200,6000])),[-6,-3.6,6])
        copied=tuple(replace(n,gesture=deepcopy(n.gesture)) for n in plan.notes)
        self.assertEqual(BowedPerformancePlan.from_notes(copied),plan)
        with self.assertRaisesRegex(ValueError,'Conflicting'):resolve((a,replace(b,bow=replace(b.bow,color_curve=SpectralColorCurve.constant(1)))))
        with self.assertRaises(ValueError):BowedPerformancePlan.from_notes((replace(copied[0],string_event=replace(copied[0].string_event,pitch=51)),copied[1]))
    def test_invalid_curve_units_precision_clocks_and_dangling_transitions(self):
        for create in (lambda:ContactPoint(.5,2.01),lambda:ContactPoint(.5,1.001),lambda:ColorPoint(.5,1.01),lambda:SpectralColorCurve((ContactPoint(0,1),ContactPoint(1,1))),lambda:ResolvedControlCurve(10,10,ContactDriveCurve.constant(1))):
            with self.subTest(create=create),self.assertRaises(ValueError):create()
        notes=resolve(phrase_notes());n=notes[1]
        with self.assertRaises(ValueError):BowedPerformancePlan.from_notes((replace(n,incoming_transition=replace(n.incoming_transition,outgoing='missing')),))
        with self.assertRaises(ValueError):BowedPerformancePlan.from_notes((replace(notes[0],gesture=replace(notes[0].gesture,id='other')),notes[1]))
    def test_forged_links_crossings_contours_and_input_order(self):
        d=CelloDefinition('c','Cello');isolated=resolve((phrase_notes()[0],),d)[0]
        for change in ({'crossing_to':True},{'crossing_from':True},{'linked_to':'missing'},{'contours':[None]}):
            with self.subTest(change=change),self.assertRaises(ValueError):BowedPerformancePlan.from_notes((replace(isolated,**change),))
        notes=phrase_notes()[:2]
        first=resolve(notes,d);second=resolve(tuple(reversed(notes)),d)
        a=BowedStringAudio(d,d.strings[1]).process(first,{},6000).outputs
        b=BowedStringAudio(d,d.strings[1]).process(second,{},6000).outputs
        for port in a:np.testing.assert_array_equal(a[port],b[port])
        contours=[];copied=replace(isolated,contours=contours);contours.append(None);self.assertEqual(copied.contours,())
    def test_resolved_occupancy_includes_pizzicato_and_mixed_excitation(self):
        d=CelloDefinition('c','Cello')
        for first,second in ((Excitation.PIZZICATO,Excitation.PIZZICATO),(Excitation.ARCO,Excitation.PIZZICATO)):
            with self.subTest(first=first,second=second):
                a=resolve((BowedNote('a',0,2400,54,.6,'one',bow=BowTechnique(string='string-3',excitation=first)),),d)[0]
                b=resolve((BowedNote('b',1200,2400,55,.6,'two',bow=BowTechnique(string='string-3',excitation=second)),),d)[0]
                with self.assertRaisesRegex(ValueError,'overlap'):BowedPerformancePlan.from_notes((a,b))
    def test_contact_and_color_curves_affect_independent_real_outputs(self):
        d=CelloDefinition('c','Cello');base=BowedNote('hold',0,6000,54,.6,'m',bow=BowTechnique(string='string-3'))
        outputs=[]
        for bow in (base.bow,replace(base.bow,contact_curve=ContactDriveCurve.constant(0)),replace(base.bow,color_curve=SpectralColorCurve.constant(-6))):
            outputs.append(BowedStringAudio(d,d.strings[2]).process(resolve((replace(base,bow=bow),),d),{},7000).outputs)
        np.testing.assert_array_equal(outputs[0]['pitched'],outputs[1]['pitched']);self.assertFalse(np.any(outputs[1]['bite']))
        np.testing.assert_array_equal(outputs[0]['bite'],outputs[2]['bite']);self.assertFalse(np.array_equal(outputs[0]['pitched'],outputs[2]['pitched']))
        for x in outputs:np.testing.assert_array_equal(x['out'],x['pitched']+x['bite'])
    def test_curves_handoffs_and_noise_are_partition_invariant(self):
        d=CelloDefinition('c','Cello');notes=phrase_notes();color=SpectralColorCurve((ColorPoint(0,-6),ColorPoint(.5,6),ColorPoint(1,0)));contact=ContactDriveCurve((ContactPoint(0,0),ContactPoint(.3,2),ContactPoint(1,.25)))
        options=BowedInterpretationOptions(color_curve=color,contact_curve=contact);resolved=resolve(notes,d,options)
        for string in d.strings[1:3]:
            expected=BowedStringAudio(d,string).process(resolved,{},11000).outputs
            for size in (1,127,4093):
                pieces=list(BowedStringAudio(d,string).audio_blocks(resolved,{},11000,BlockOptions(size)))
                for port in expected:np.testing.assert_array_equal(np.concatenate([p.outputs[port] for p in pieces]),expected[port])
    def test_outgoing_contact_gain_is_frozen_and_applied_once(self):
        d=CelloDefinition('c','Cello');values=[]
        for gain in (1,2):
            a=BowedNote('a',0,2400,52,.7,'m',bow=BowTechnique(string='string-3',amplitude=BowAmplitudeShape.flat(),contact_curve=ContactDriveCurve.constant(gain)))
            b=BowedNote('b',2400,2400,54,.3,'m',bow=BowTechnique(string='string-3',amplitude=BowAmplitudeShape.flat(),contact_curve=ContactDriveCurve.constant(0)))
            values.append(BowedStringAudio(d,d.strings[2]).process(resolve((a,b),d),{},5000).outputs['bite'][2400])
        self.assertNotEqual(values[0],0);self.assertEqual(values[1],values[0]*2)
    def test_injected_contact_factory_changes_actual_stem_and_identity(self):
        class QuietContact(BowContactNoise):
            def process_block(self,notes,inputs,block,state):
                result=super().process_block(notes,inputs,block,state);return DeviceAudio({'out':result.outputs['out']*0},{})
        class QuietFactory(ContactNoiseFactory):
            implementation_id='test.quiet-contact-v1'
            def create(self,d,s):return QuietContact(d,s)
        class Config(EquipmentStudioConfig):
            def get_bowed_contact_factory_class(self):return QuietFactory
        song=MusicalSong('Probe',4800,(MusicalPart('cello',InstrumentFamily.STRING,(BowedNote('hold',0,2400,54,.6,'m'),)),))
        studio=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');binding=PerformanceBinding((PartAssignment('cello','cello'),));out=[]
        for config in (EquipmentStudioConfig,Config):
            with tempfile.TemporaryDirectory() as directory,EquipmentStudio(studio,config).session(song,binding).export(Path(directory)/'probe.wav') as r:
                out.append((r.render_id,r.wav_sha256,r.signals[SignalRef(('cello',),'pitched')][:4800],r.signals[SignalRef(('cello',),'bite')][:4800]))
                self.assertIn(SignalRef(('cello','strings','string-3','contact'),'out'),r.signals)
        self.assertNotEqual(out[0][0],out[1][0]);self.assertNotEqual(out[0][1],out[1][1]);np.testing.assert_array_equal(out[0][2],out[1][2]);self.assertFalse(np.any(out[1][3]))

    def test_each_harmonic_child_runs_once_and_disposes_its_typed_state(self):
        class State(HarmonicState):
            closes=0
            def close(self):self.closes+=1;super().close()
        class Observed(HarmonicStringSource):
            def __init__(self,d,s):super().__init__(d,s);self.frames=0;self.state=None
            def block_state(self,notes,frames):self.state=State(self.selected(notes));return self.state
            def process_block(self,notes,inputs,block,state):
                self.frames+=block.frames;return super().process_block(notes,inputs,block,state)
        class Factory(HarmonicSourceFactory):
            implementation_id='test.observed-harmonic-v1'
            instances=[]
            def create(self,d,s):
                source=Observed(d,s);self.instances.append(source);return source
        class Config(EquipmentStudioConfig):
            def get_bowed_harmonic_factory_class(self):return Factory
        song=MusicalSong('Probe',4800,(MusicalPart('cello',InstrumentFamily.STRING,(BowedNote('hold',0,2400,54,.6,'m'),)),))
        studio=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');binding=PerformanceBinding((PartAssignment('cello','cello'),));session=EquipmentStudio(studio,Config).session(song,binding)
        hashes=[]
        for run in range(2):
            with tempfile.TemporaryDirectory() as directory,session.export(Path(directory)/'probe.wav') as result:
                hashes.append(result.wav_sha256);expected=next(p.output_frames for p in result.plan.devices if p.definition.id=='cello')
            sources=Factory.instances[run*4:(run+1)*4];self.assertEqual(len(sources),4)
            for source in sources:self.assertEqual(source.frames,expected);self.assertEqual(source.state.closes,1);self.assertEqual(source.state.notes,())
        self.assertEqual(*hashes)


class StateLifetimeTests(unittest.TestCase):
    def test_typed_state_closes_on_completion_early_close_and_failure(self):
        class State(ComponentState):
            def __init__(self):self.closes=0
            def close(self):self.closes+=1
        class Source(AudioComponent):
            def __init__(self,fail=False):self.state=State();self.fail=fail
            def block_state(self,notes,frames):return self.state
            def process(self,notes,inputs,frames):return DeviceAudio({'out':np.zeros(frames)},{})
            def process_block(self,notes,inputs,block,state):
                if self.fail:raise RuntimeError('render failed')
                return DeviceAudio({'out':np.zeros(block.frames)},{})
        for mode in ('complete','close','failure'):
            with self.subTest(mode=mode):
                source=Source(mode=='failure');stream=source.audio_blocks((),{},32,BlockOptions(8))
                if mode=='complete':list(stream)
                elif mode=='close':next(stream);stream.close();stream.close()
                else:
                    with self.assertRaisesRegex(RuntimeError,'render failed'):next(stream)
                self.assertEqual(source.state.closes,1)
    def test_cleanup_failure_preserves_render_exception(self):
        class State(ComponentState):
            def close(self):raise ValueError('cleanup failed')
        class Source(AudioComponent):
            def block_state(self,notes,frames):return State()
            def process(self,notes,inputs,frames):raise RuntimeError('render failed')
            def process_block(self,notes,inputs,block,state):raise RuntimeError('render failed')
        with self.assertRaisesRegex(RuntimeError,'render failed'):list(Source().audio_blocks((),{},8,BlockOptions(8)))
