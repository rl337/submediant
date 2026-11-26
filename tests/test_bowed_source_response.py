"""Neutral compatibility and isolated changes to source spectrum/dynamics."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.bowed_source_response import SourceResponse,SourceResponseModel,SourceResponseConfig,SourceResponseFactory,SourceResponseSource
from submediant.bowed_contact import ContactState,BowedContactConfig
from scripts.bowed_source_response_study import SourceStudyConfig
from submediant.bowed_physics import scratch_model,definition
from submediant.bowed_dsp import BowedInstrumentFactory,HarmonicSourceFactory
from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions,Excitation,BowStyle
from submediant.phrase_directions import BeatClock,PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json

class SourceResponseTests(unittest.TestCase):
    def setUp(self):
        self.seed=replace(ContactState.initial(scratch_model('viola'),False,False).compile(),bow_fraction=.125,rolloff=1.6)
        self.factory=get_injector(SourceStudyConfig()).inject(BowedInstrumentFactory)
        self.performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    def render(self,m,notes=None):
        notes=notes or (BowedNote('a',0,4800,60,.7,'m',bow=BowTechnique(string='string-2')),)
        d=definition(m);resolved=self.performer.resolve(d,notes,(),BeatClock(120));return self.factory.create(d).process(resolved,{},12000).outputs['out']
    def test_neutral_and_pizzicato_are_exact(self):
        zero=SourceResponseModel.from_contact(self.seed,SourceResponse())
        np.testing.assert_array_equal(self.render(self.seed),self.render(zero))
        notes=(BowedNote('p',0,4800,60,.7,'m',bow=BowTechnique(string='string-2',excitation=Excitation.PIZZICATO)),)
        active=SourceResponseModel.from_contact(self.seed,SourceResponse(1,2))
        np.testing.assert_array_equal(self.render(self.seed,notes),self.render(active,notes))
    def test_schema_bounds_and_real_factory_substitution(self):
        m=SourceResponseModel.from_contact(self.seed,SourceResponse(.5,1))
        self.assertEqual(m,SourceResponseModel.parse(canonical_json(m.payload())))
        for kw in ({'coupling_mix':-1},{'dynamic_slope':3},{'dynamic_slope':float('nan')}):
            with self.assertRaises(ValueError):SourceResponse(**kw)
        raw=m.payload();raw['response']['unknown']=1
        with self.assertRaises(ValueError):SourceResponseModel.parse(canonical_json(raw))
        class Marker(SourceResponseFactory):pass
        class Custom(SourceStudyConfig):
            def get_contact_factory_class(self):return Marker
        self.assertIsInstance(get_injector(Custom()).inject(HarmonicSourceFactory),Marker)
    def test_notch_removed_and_dynamic_spectrum_changes_at_constant_norm(self):
        d=definition(SourceResponseModel.from_contact(self.seed,SourceResponse(1,2)))
        src=get_injector(SourceStudyConfig()).inject(HarmonicSourceFactory).create(d,d.strings[1])
        def coefficients(v):
            n=BowedNote('n',0,4800,60,v,'m',bow=BowTechnique(string='string-2'))
            return src.weights(self.performer.resolve(d,(n,),(),BeatClock(120))[0])[1]
        pp,mf,ff=(coefficients(v) for v in (.35,.6,.8))
        self.assertGreater(abs(mf[7]),.01)
        self.assertGreater(float(np.sum(ff[4:]**2)),float(np.sum(pp[4:]**2)))
        for w in (pp,mf,ff):self.assertAlmostEqual(float(w@w),1)
    def test_mf_dynamic_anchor_exact_and_block_slur_continuity(self):
        a=SourceResponseModel.from_contact(self.seed,SourceResponse(.5,0));b=SourceResponseModel.from_contact(self.seed,SourceResponse(.5,2))
        notes=tuple(BowedNote(str(i),i*2400,2400,60+i*2,.6,'m',bow=BowTechnique(string='string-2',style=BowStyle.SLUR,stroke='s')) for i in range(2))
        np.testing.assert_array_equal(self.render(a,notes),self.render(b,notes))
        self.assertFalse(np.array_equal(self.render(a,notes),self.render(self.seed,notes)))
        d=definition(b);resolved=self.performer.resolve(d,notes,(),BeatClock(120));device=get_injector(SourceStudyConfig()).inject(HarmonicSourceFactory).create(d,d.strings[1])
        expected=device.process(resolved,{},12000).outputs['out']
        actual=np.concatenate([r.outputs['out'] for r in device.audio_blocks(resolved,{},12000,BlockOptions(137))])
        np.testing.assert_array_equal(expected,actual)

    def test_zero_sign_velocity_and_contact_unchanged(self):
        from submediant.bowed_dsp import ContactNoiseFactory
        np.testing.assert_array_equal(SourceResponseSource.coupling(np.array([-1e-20,0.,1e-20]),1),[-1.,1.,1.])
        active=SourceResponseModel.from_contact(self.seed,SourceResponse(.5,2));d=definition(active)
        notes=(BowedNote('n',0,2400,60,0.,'m',bow=BowTechnique(string='string-2')),)
        np.testing.assert_array_equal(self.render(active,notes),np.zeros(12000))
        notes=(replace(notes[0],velocity=.8),);resolved=self.performer.resolve(d,notes,(),BeatClock(120))
        contact=get_injector(SourceStudyConfig()).inject(ContactNoiseFactory)
        np.testing.assert_array_equal(contact.create(d,d.strings[1]).process(resolved,{},12000).outputs['out'],contact.create(definition(self.seed),d.strings[1]).process(resolved,{},12000).outputs['out'])
        self.assertTrue(np.isfinite(self.render(active,notes)).all())
