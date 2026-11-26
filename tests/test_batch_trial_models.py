import unittest
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from submediant.batch_trial_models import BatchTrialModel,BatchTrialRenderer,TARGETS,prior
from submediant.guitar_candidate import GuitarCandidateFactory,GuitarPhysicsModel
from submediant.instrument_description import canonical_json
from scripts.physics_batch_study import BatchConfig,vector
from submediant.spectral_energy import BandEnergyAnalyzer

class BatchTrialTests(unittest.TestCase):
    def setUp(self):
        self.injector=get_injector(BatchConfig());self.renderer=self.injector.inject(BatchTrialRenderer)
    def test_all_prior_serialization_and_deterministic_prefixes(self):
        for target in TARGETS:
            for path in ('scratch','extended'):
                with self.subTest(target=target,path=path):
                    m=prior(target,path);copy=BatchTrialModel.parse(canonical_json(m.payload()));self.assertEqual(copy,m)
                    pitch=40 if target.endswith('bass') else 55 if target=='cello' else None
                    a=self.renderer.render(m,pitch,6000);b=self.renderer.render(copy,pitch,6000)
                    np.testing.assert_array_equal(a,b);self.assertGreater(float(a@a),0);self.assertLess(float(max(abs(a))),1)
    def test_bass_reuses_exact_shared_modal_math(self):
        m=prior('solid-wood-bass','scratch');factory=self.injector.inject(GuitarCandidateFactory)
        physical=GuitarPhysicsModel.parse(m.baseline)
        expected=factory.render_note(physical,40,'string-1',6000)
        actual=self.renderer.render(m,40,6000,velocity=1)
        np.testing.assert_array_equal(actual,expected)
        self.assertGreater(float(self.renderer.render(m,28,24000)@self.renderer.render(m,28,24000)),0)
    def test_feature_scale_invariance_and_no_mutation(self):
        analyzer=self.injector.inject(BandEnergyAnalyzer);x=self.renderer.render(prior('solid-wood-bass','scratch'),28,24000)
        original=x.copy();a=vector(analyzer,x,41.2);b=vector(analyzer,x*.2,41.2)
        np.testing.assert_allclose(a,b,atol=1e-14,rtol=1e-12);np.testing.assert_array_equal(x,original)
    def test_native_cello_matches_existing_study(self):
        from scripts.fit_cello_reference import generated,features
        y=self.renderer.render(prior('cello','extended'),55,5648)
        np.testing.assert_array_equal(features(y[3600:],440*2**((55-69)/12)),generated(55,0,337))
    def test_invalid_contracts_fail_before_dsp(self):
        with self.assertRaises(ValueError):self.renderer.render(prior('cedar-bass','scratch'),20,6000)
        with self.assertRaises(ValueError):self.renderer.render(prior('kick','scratch'),None,120001)
        with self.assertRaises(ValueError):replace(prior('kick','scratch'),path='extended')
        with self.assertRaises(ValueError):self.renderer.render(prior('cedar-bass','extended'),40,100000)

if __name__=='__main__':unittest.main()
