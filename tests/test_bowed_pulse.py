"""Additive tremolo-copy contracts, neutral parity and streaming continuity."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.bowed_pulse import PulseResponse, PulseBowedModel, PulseEnvelope, PulseHarmonicSource
from scripts.bowed_pulse_audition import PulseStudyConfig
from scripts.bowed_contact_study import ContactStudyConfig
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model, definition
from submediant.bowed_dsp import BowedInstrumentFactory, HarmonicSourceFactory
from submediant.bowed_performance import BowedNote, BowTechnique, BowStyle, BowedPerformer, BowedInterpretationOptions, Excitation
from submediant.bowed_controls import ContactDriveCurve
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json

class BowedPulseTests(unittest.TestCase):
    def setUp(self):
        self.seed=ContactState.initial(scratch_model('violin'),False,False).compile()
        self.performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        self.factory=get_injector(PulseStudyConfig()).inject(BowedInstrumentFactory)
    def notes(self,contact=2,excitation=Excitation.ARCO):
        return tuple(BowedNote(str(i),i*2400,2400,67+i*2,.7,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR,contact_curve=ContactDriveCurve.constant(contact),excitation=excitation)) for i in range(2)) if excitation is Excitation.ARCO else (BowedNote('p',0,4800,67,.7,'m',bow=BowTechnique(string='string-2',excitation=excitation)),)
    def render(self,model,notes,factory=None):
        d=definition(model);resolved=self.performer.resolve(d,notes,(),BeatClock(120))
        return (factory or self.factory).create(d).process(resolved,{},24000).outputs['out']
    def test_clone_cycle_and_bounds(self):
        response=PulseResponse(rate_hz=120,clone_gain=.2);frames=np.array([1000,1050,1100,1150,1200])
        p=PulseEnvelope().cycle(response,frames)
        np.testing.assert_allclose(p,[1,.5,0,.5,1],atol=1e-14)
        self.assertEqual(PulseEnvelope().cycle(replace(response,steady=True),frames).tolist(),[.5]*5)
        for kw in ({'clone_gain':-.1},{'rate_hz':201},{'rate_hz':float('nan')},{'steady':1}):
            with self.assertRaises(ValueError):PulseResponse(**kw)
    def test_neutral_no_bite_pizzicato_and_old_dispatch_exact(self):
        old=get_injector(ContactStudyConfig()).inject(BowedInstrumentFactory)
        for notes,response in ((self.notes(),PulseResponse(clone_gain=0)),(self.notes(1),PulseResponse()),(self.notes(excitation=Excitation.PIZZICATO),PulseResponse())):
            expected=self.render(self.seed,notes,old)
            np.testing.assert_array_equal(expected,self.render(self.seed,notes))
            np.testing.assert_array_equal(expected,self.render(PulseBowedModel.from_contact(self.seed,response),notes))
    def test_source_is_original_plus_twenty_percent_tremolo_copy(self):
        from submediant.bowed_contact import BowedContactSource
        from submediant.bowed_continuity import ContinuousBowedOptions
        model=PulseBowedModel.from_contact(self.seed,PulseResponse());d=definition(model);notes=self.performer.resolve(d,self.notes(),(),BeatClock(120))
        options=ContinuousBowedOptions(portamento_frames=288);pulse=PulseEnvelope()
        old=BowedContactSource(d,d.strings[1],options).process(notes,{},8000).outputs['out']
        source=PulseHarmonicSource(d,d.strings[1],options,pulse)
        expected=old.copy();frames=np.arange(4800);gate=pulse.gate(notes[0],frames)
        expected[:4800]+=old[:4800]*.2*gate*pulse.cycle(model.pulse,frames)
        np.testing.assert_array_equal(expected,source.process(notes,{},8000).outputs['out'])
        for size in (17,137,2048):
            actual=np.concatenate([b.outputs['out'] for b in source.audio_blocks(notes,{},8000,BlockOptions(size))])
            np.testing.assert_array_equal(expected,actual)
        self.assertGreater(np.linalg.norm(expected-old),0)
    def test_schema_and_factory_injection(self):
        from submediant.bowed_dsp import HarmonicSourceFactory
        model=PulseBowedModel.from_contact(self.seed,PulseResponse())
        self.assertEqual(model,PulseBowedModel.parse(canonical_json(model.payload())))
        raw=model.payload();raw['pulse']['surprise']=0
        with self.assertRaises(ValueError):PulseBowedModel.parse(canonical_json(raw))
        class Marker(PulseEnvelope):pass
        class Custom(PulseStudyConfig):
            def get_pulse_envelope_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(HarmonicSourceFactory).pulse,Marker)
    def test_stationary_copy_has_expected_sidebands_and_mean(self):
        frames=np.arange(24000);response=PulseResponse(rate_hz=200)
        pulse=PulseEnvelope().cycle(response,frames)
        self.assertAlmostEqual(float(np.mean(pulse)),.5)
        for carrier in (440,11600):
            x=np.sin(2*np.pi*carrier*frames/24000);y=x+x*.2*pulse
            spectrum=np.abs(np.fft.rfft(y))*2/len(y)
            self.assertAlmostEqual(spectrum[carrier],1.1,places=11)
            for side in (carrier-200,carrier+200):self.assertAlmostEqual(spectrum[side],.05,places=11)
            spectrum[[carrier-200,carrier,carrier+200]]=0
            self.assertLess(float(np.max(spectrum)),1e-11)
    def test_shared_crossing_and_unchanged_contact(self):
        from submediant.bowed_dsp import ContactNoiseFactory
        model=PulseBowedModel.from_contact(self.seed,PulseResponse(rate_hz=200));d=definition(model)
        notes=self.notes();notes=(notes[0],replace(notes[1],bow=replace(notes[1].bow,string='string-3')))
        resolved=self.performer.resolve(d,notes,(),BeatClock(120))
        self.assertEqual(resolved[0].gesture.id,resolved[1].gesture.id)
        for string in d.strings:
            src=get_injector(PulseStudyConfig()).inject(HarmonicSourceFactory).create(d,string)
            expected=src.process(resolved,{},24000).outputs['out']
            for size in (17,137):
                np.testing.assert_array_equal(expected,np.concatenate([b.outputs['out'] for b in src.audio_blocks(resolved,{},24000,BlockOptions(size))]))
            contact=get_injector(PulseStudyConfig()).inject(ContactNoiseFactory)
            np.testing.assert_array_equal(contact.create(d,string).process(resolved,{},24000).outputs['out'],contact.create(definition(self.seed),string).process(resolved,{},24000).outputs['out'])
    def test_boosted_gate_is_bounded_and_old_snapshot_is_exact(self):
        from submediant.bowed_controls import ContactPoint
        response=PulseResponse(gate_boost=3)
        model=PulseBowedModel.from_contact(self.seed,response);d=definition(model)
        notes=self.notes(1.25);resolved=self.performer.resolve(d,notes,(),BeatClock(120));frames=np.array([1000,2000,3000])
        gate=PulseEnvelope().gate(resolved[0],frames,response)
        np.testing.assert_array_equal(gate,np.full(3,.5))
        neutral=PulseBowedModel.from_contact(self.seed,PulseResponse());raw=neutral.payload();del raw['pulse']['gate_boost']
        self.assertEqual(PulseBowedModel.parse(canonical_json(raw)),neutral)
        np.testing.assert_array_equal(self.render(neutral,self.notes()),self.render(PulseBowedModel.parse(canonical_json(raw)),self.notes()))
        for boost in (0,7,float('nan')):
            with self.assertRaises(ValueError):PulseResponse(gate_boost=boost)
