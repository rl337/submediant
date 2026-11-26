"""Model-owned pressure response, compatibility and full-graph playback."""
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
import numpy as np
from pyiv import get_injector
from submediant.bowed_pressure import PressureResponse, PressureBowedModel, PressureBowedConfig, PressureExcitation
from submediant.bowed_contact import ContactState, BowedContactConfig
from scripts.bowed_contact_study import ContactStudyConfig
from scripts.bowed_pressure_study import PressureStudyConfig
from submediant.bowed_physics import scratch_model, definition
from submediant.bowed_performance import BowedNote, BowTechnique, BowStyle, BowedPerformer, BowedInterpretationOptions, Excitation
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.bowed_dsp import BowedInstrumentFactory, HarmonicSourceFactory, ContactNoiseFactory
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.instrument_description import canonical_json
from submediant.audio_component import BlockOptions


class BowedPressureTests(unittest.TestCase):
    def setUp(self):
        self.base=ContactState.initial(scratch_model('cello'),False,False).compile()
        self.performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        self.old=get_injector(ContactStudyConfig()).inject(BowedInstrumentFactory)
        self.injector=get_injector(PressureStudyConfig());self.new=self.injector.inject(BowedInstrumentFactory)
    def note(self,pressure=.6,**kw):
        return BowedNote('n',0,4800,48,.7,'m',bow=BowTechnique(string='string-2',pressure=pressure,**kw))
    def render(self,model,notes,factory=None,frames=12000):
        d=definition(model);resolved=self.performer.resolve(d,tuple(notes),(),BeatClock(120))
        return (factory or self.new).create(d).process(resolved,{},frames).outputs['out']
    def child(self,model,n,kind):
        d=definition(model);resolved=self.performer.resolve(d,(n,),(),BeatClock(120))
        source=self.injector.inject(kind).create(d,d.strings[1])
        return source.process(resolved,{},8000).outputs['out']

    def test_old_neutral_reference_and_pizzicato_are_exact(self):
        neutral=PressureBowedModel.from_contact(self.base,PressureResponse())
        active=PressureBowedModel.from_contact(self.base,PressureResponse(attack_exponent=-.5,color_slope=4,contact_exponent_delta=1))
        for pressure in (.05,.3,.6,.9,1.):
            n=self.note(pressure);old=self.render(self.base,[n],self.old)
            np.testing.assert_array_equal(old,self.render(self.base,[n]))
            np.testing.assert_array_equal(old,self.render(neutral,[n]))
            pluck=replace(n,bow=replace(n.bow,excitation=Excitation.PIZZICATO))
            np.testing.assert_array_equal(self.render(self.base,[pluck],self.old),self.render(active,[pluck]))
        np.testing.assert_array_equal(self.render(self.base,[self.note()],self.old),self.render(active,[self.note()]))

    def test_contact_only_leaves_tonal_source_exact_and_scales_noise_once(self):
        model=PressureBowedModel.from_contact(self.base,PressureResponse(contact_exponent_delta=1))
        for p in (.3,.9):
            n=self.note(p)
            np.testing.assert_array_equal(self.child(self.base,n,HarmonicSourceFactory),self.child(model,n,HarmonicSourceFactory))
            np.testing.assert_allclose(self.child(model,n,ContactNoiseFactory),self.child(self.base,n,ContactNoiseFactory)*(p/.6),atol=2e-18,rtol=2e-15)

    def test_attack_color_and_amplitude_are_independent(self):
        n=self.note(.9)
        attack=PressureBowedModel.from_contact(self.base,PressureResponse(attack_exponent=-.5))
        old=self.child(self.base,n,HarmonicSourceFactory);new=self.child(attack,n,HarmonicSourceFactory)
        self.assertGreater(np.linalg.norm(new[:1000]),np.linalg.norm(old[:1000]))
        color=PressureBowedModel.from_contact(self.base,PressureResponse(color_slope=4))
        np.testing.assert_array_equal(self.child(self.base,n,ContactNoiseFactory),self.child(color,n,ContactNoiseFactory))
        self.assertGreater(np.linalg.norm(self.child(color,n,HarmonicSourceFactory)-old),.01)
        from submediant.bowed_amplitude import AmplitudePoint
        half=replace(n,bow=replace(n.bow,amplitude=BowAmplitudeShape((AmplitudePoint(0,.5),AmplitudePoint(1,.5)))))
        np.testing.assert_array_equal(self.render(attack,[half]),self.render(attack,[n])*.5)
        zero=replace(n,bow=replace(n.bow,amplitude=BowAmplitudeShape((AmplitudePoint(0,0),AmplitudePoint(1,0)))))
        self.assertFalse(np.any(self.render(attack,[zero])))

    def test_schema_bounds_reload_and_config_substitution(self):
        model=PressureBowedModel.from_contact(self.base,PressureResponse(contact_exponent_delta=1))
        self.assertEqual(PressureBowedModel.parse(canonical_json(model.payload())),model)
        for kwargs in ({'reference_pressure':0},{'attack_exponent':4},{'contact_exponent_delta':8},{'color_slope':float('nan')}):
            with self.assertRaises(ValueError):PressureResponse(**kwargs)
        raw=model.payload();raw['pressure_response']['surprise']=1
        with self.assertRaises(ValueError):PressureBowedModel.parse(canonical_json(raw))
        class Marker(PressureExcitation):pass
        class Custom(PressureStudyConfig):
            def get_pressure_excitation_class(self):return Marker
        inj=get_injector(Custom());self.assertIsInstance(inj.inject(HarmonicSourceFactory).response,Marker)
        self.assertIs(inj.inject(HarmonicSourceFactory).response,inj.inject(ContactNoiseFactory).response)

    def test_short_handoffs_editorial_pressure_and_block_partitions(self):
        from submediant.bowed_performance import PerformanceContour
        from submediant.phrase_directions import DirectionProfile
        model=PressureBowedModel.from_contact(self.base,PressureResponse(attack_exponent=-.5,color_slope=4,contact_exponent_delta=1))
        ns=(replace(self.note(.3,stroke='s',style=BowStyle.SLUR),duration_frames=1200),
            BowedNote('b',1200,137,50,.7,'m',bow=BowTechnique(string='string-2',pressure=.9,stroke='s',style=BowStyle.SLUR)),
            BowedNote('c',1337,1200,51,.7,'m',bow=BowTechnique(string='string-2',pressure=.7,stroke='s',style=BowStyle.SLUR)),
            BowedNote('d',2537,1200,55,.7,'m',bow=BowTechnique(string='string-3',pressure=.8,stroke='s',style=BowStyle.SLUR)))
        d=definition(model);resolved=self.performer.resolve(d,ns,(),BeatClock(120))
        contour=PerformanceContour('test',0,3737,0,.2,0,0,0,.1)
        resolved=tuple(replace(n,contours=(contour,)) for n in resolved)
        for kind in (HarmonicSourceFactory,ContactNoiseFactory):
            for string in d.strings:
                def run(size):
                    source=self.injector.inject(kind).create(d,string)
                    return np.concatenate([b.outputs['out'] for b in source.audio_blocks(resolved,{},10000,BlockOptions(size))])
                expected=run(10000)
                for size in (17,137,2048):np.testing.assert_array_equal(expected,run(size))
                self.assertTrue(np.isfinite(expected).all())
        from scripts.urmp_phrase_study import studio_replay
        expected=self.render(model,ns,frames=10000)
        class Tiny(PressureBowedConfig):
            def get_block_options(self):return BlockOptions(137)
        with tempfile.TemporaryDirectory() as folder:
            np.testing.assert_array_equal(expected,studio_replay(d,ns,10000,Tiny,Path(folder)))
        neutral=PressureBowedModel.from_contact(self.base,PressureResponse())
        np.testing.assert_array_equal(self.render(self.base,ns,self.old,10000),self.render(neutral,ns,frames=10000))

    def test_contact_handoff_multiplier_is_applied_once(self):
        model=PressureBowedModel.from_contact(self.base,PressureResponse(contact_exponent_delta=1))
        ns=(replace(self.note(.9,stroke='s',style=BowStyle.SLUR),duration_frames=1200),
            BowedNote('b',1200,1200,50,.7,'m',bow=BowTechnique(string='string-2',pressure=.9,stroke='s',style=BowStyle.SLUR)))
        waves=[]
        for m in (self.base,model):
            d=definition(m);resolved=self.performer.resolve(d,ns,(),BeatClock(120))
            source=self.injector.inject(ContactNoiseFactory).create(d,d.strings[1])
            waves.append(source.process(resolved,{},5000).outputs['out'])
        np.testing.assert_allclose(waves[1],waves[0]*1.5,atol=2e-18,rtol=3e-15)
        with self.assertRaises(ValueError):self.old.create(definition(model))
        for kwargs in ({'reference_pressure':.1,'contact_exponent_delta':2},
                       {'reference_pressure':.9,'attack_seconds':.06,'attack_exponent':-.75}):
            with self.assertRaises(ValueError):PressureResponse(**kwargs)

    def test_outgoing_attack_is_frozen_while_pressure_factors_remain_live(self):
        from submediant.bowed_performance import PerformanceContour
        from submediant.audio_component import AudioBlock
        model=PressureBowedModel.from_contact(self.base,PressureResponse(attack_exponent=-.5,contact_exponent_delta=1))
        ns=(replace(self.note(.3,stroke='s',style=BowStyle.SLUR),duration_frames=1200),
            BowedNote('b',1200,1200,50,.7,'m',bow=BowTechnique(string='string-2',pressure=.8,stroke='s',style=BowStyle.SLUR)))
        d=definition(model);resolved=self.performer.resolve(d,ns,(),BeatClock(120))
        contour=PerformanceContour('increase',1200,1600,0,.3,0,0,0,0)
        resolved=tuple(replace(n,contours=(contour,)) for n in resolved)
        source=self.injector.inject(ContactNoiseFactory).create(d,d.strings[1]);state=source.block_state(resolved,5000)
        try:
            source.process_block(resolved,{},AudioBlock(0,1200,5000),state)
            age=1199/24000;tau=.026*(.3/.6)**(-.5)
            expected=(-np.expm1(-age/tau))**2*(.25+np.exp(-age/.025))*.7*d.bite.as_dsp_float()
            self.assertAlmostEqual(state.last.gain,expected,places=14)
            frozen=state.last.gain
            # Pressure has risen to .6: live sustain/contact factors are both 1.
            np.testing.assert_array_equal(source.outgoing_envelope(resolved[0],np.array([1200,1300])),np.ones(2))
            self.assertEqual(state.last.gain,frozen)
        finally:source.release_block_state(state)
