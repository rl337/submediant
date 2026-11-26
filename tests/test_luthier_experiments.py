from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_bowed import ResearchResponse,ResearchBowedModel
from submediant.bowed_source_response import SourceResponse,SourceResponseModel
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model,definition
from submediant.bowed_dsp import BowedInstrumentFactory,HarmonicSourceFactory
from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions,Excitation
from submediant.phrase_directions import BeatClock,PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json
from scripts.luthier_experiments import ExperimentConfig,TextureExperimentConfig,pareto_indices,bundle_metrics

class LuthierExperimentTests(unittest.TestCase):
    def setUp(self):
        seed=replace(ContactState.initial(scratch_model('viola'),False,False).compile(),bow_fraction=.125,rolloff=1.6)
        self.seed=SourceResponseModel.from_contact(seed,SourceResponse())
        self.inj=get_injector(ExperimentConfig());self.factory=self.inj.inject(BowedInstrumentFactory)
        self.performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    def resolved(self,m,velocity=.7,pizz=False):
        from submediant.bowed_controls import ContactDriveCurve
        d=definition(m)
        n=BowedNote('n',0,4800,60,velocity,'m',bow=BowTechnique(string='string-2',excitation=Excitation.PIZZICATO if pizz else Excitation.ARCO,contact_curve=None if pizz else ContactDriveCurve.constant(2)))
        return d,self.performer.resolve(d,(n,),(),BeatClock(120))
    def render(self,m,velocity=.7,pizz=False):
        d,n=self.resolved(m,velocity,pizz);return self.factory.create(d).process(n,{},12000).outputs['out']
    def test_zero_and_pizzicato_exact(self):
        zero=ResearchBowedModel.from_source(self.seed)
        np.testing.assert_array_equal(self.render(zero),self.render(self.seed))
        active=replace(zero,research=ResearchResponse(notch_floor=.24,notch_mix=1,color=8,clone_gain=.5))
        np.testing.assert_array_equal(self.render(active,pizz=True),self.render(self.seed,pizz=True))
        np.testing.assert_array_equal(self.render(active,velocity=0),np.zeros(12000))
    def test_untouched_coefficients_and_energy(self):
        zero=ResearchBowedModel.from_source(self.seed);active=replace(zero,research=ResearchResponse(notch_floor=.24,notch_mix=1))
        def weights(m):
            d,n=self.resolved(m);return self.inj.inject(HarmonicSourceFactory).create(d,d.strings[1]).weights(n[0])[1]
        a,b=weights(zero),weights(active);mask=abs(np.sin(np.pi*np.arange(1,66)*.125))>=.24
        np.testing.assert_array_equal(a[mask],b[mask]);self.assertGreater(b@b,a@a);self.assertGreater(abs(b[7]),abs(a[7]))
    def test_composed_source_blocks_serialization_bounds(self):
        for color in (-8,8):
            m=ResearchBowedModel.from_source(self.seed,ResearchResponse(notch_floor=.24,notch_mix=1,color=color,clone_gain=.5))
            self.assertEqual(m,ResearchBowedModel.parse(canonical_json(m.payload())))
            d,n=self.resolved(m);device=self.inj.inject(HarmonicSourceFactory).create(d,d.strings[1]);expected=device.process(n,{},12000).outputs['out']
            actual=np.concatenate([v.outputs['out'] for v in device.audio_blocks(n,{},12000,BlockOptions(137))]);np.testing.assert_array_equal(actual,expected);self.assertTrue(np.isfinite(actual).all())
        with self.assertRaises(ValueError):ResearchResponse(rate_hz=201)
        with self.assertRaises(ValueError):ResearchBowedModel.from_source(replace(self.seed,response=SourceResponse(.25)),ResearchResponse(notch_mix=1))
        get_injector(TextureExperimentConfig()).inject(BowedInstrumentFactory)
    def test_pareto_preserves_tradeoffs(self):
        rows=[dict(fineLoss=a,contrastMse=b) for a,b in ((2,2),(1,3),(3,1),(3,3))]
        self.assertEqual(set(pareto_indices(rows)),{0,1,2})

    def test_zero_sign_and_floor_boundary(self):
        from submediant.luthier_bowed import ResearchSource
        values=ResearchSource.corrected_coupling(np.array([-1e-20,0.,1e-20,.24,-.24]),.24,1.)
        np.testing.assert_allclose(values,[-.24,.24,.24,.24,-.24],rtol=0,atol=1e-15)
