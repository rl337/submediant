import unittest
import numpy as np
from scripts.bowed_dynamic_layers_study import grid,rms_match
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model
from submediant.bowed_source_response import SourceResponseModel
from submediant.instrument_description import canonical_json
class DynamicLayerTests(unittest.TestCase):
    def test_grid_preserves_baseline_and_bounds(self):
        seed=ContactState.initial(scratch_model('violin'),False,False).compile();models=grid(seed)
        self.assertEqual(models[0].rolloff,seed.rolloff)
        self.assertEqual(models[0].response.coupling_mix,0)
        self.assertEqual(len(models),len({canonical_json(m.payload()) for m in models}))
        for m in models:
            self.assertEqual(m.response.dynamic_slope,0)
            self.assertEqual(m.profile,seed.profile)
            self.assertEqual(m,SourceResponseModel.parse(canonical_json(m.payload())))
    def test_match_uses_only_sustain_and_preserves_envelope(self):
        x=np.sin(np.arange(36000)*.07)*.2;x[:3000]*=2;x[24000:]=0
        y,g=rms_match(x);np.testing.assert_array_equal(y,x*g)
        self.assertAlmostEqual(float(np.sqrt(np.mean(y[3600:21600]**2))),.08)
        with self.assertRaises(ValueError):rms_match(np.zeros(36000))
if __name__=='__main__':unittest.main()
