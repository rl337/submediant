"""Musical scheduling checks for the offline frozen-model audition."""
import unittest
import numpy as np
from scripts.rock_physics_comparison import render_strings,string_state
from submediant.guitar_candidate import GuitarPhysicsModel,GuitarPhysicsCompiler,GuitarPhysicsBank,GuitarCandidateOptions
from submediant.performance_model import Note
from submediant.batch_trial_models import BASS_TUNING

class RockPhysicsComparisonTests(unittest.TestCase):
    def test_six_string_native_candidate_arithmetic_and_blocks(self):
        model=GuitarPhysicsModel();compiler=GuitarPhysicsCompiler()
        notes=(Note('one',100,2000,40,.4,'string-1'),Note('two',2300,1500,43,.5,'string-1'))
        expected=GuitarPhysicsBank(model,compiler,GuitarCandidateOptions()).process(notes,{},12000).outputs['out']
        actual=render_strings(model,notes,12000,model.tuning,compiler,2048)
        np.testing.assert_array_equal(actual,expected)
        np.testing.assert_array_equal(actual,render_strings(model,notes,12000,model.tuning,compiler,4096))

    def test_bass_gates_and_voice_validation(self):
        model=GuitarPhysicsModel(mode_count=64);compiler=GuitarPhysicsCompiler()
        short=(Note('one',0,1000,28,.4,'string-1'),)
        long=(Note('one',0,4000,28,.4,'string-1'),)
        a=render_strings(model,short,12000,BASS_TUNING,compiler)
        b=render_strings(model,long,12000,BASS_TUNING,compiler)
        np.testing.assert_array_equal(a[:1000],b[:1000]);self.assertFalse(np.any(a[3600:]));self.assertTrue(np.any(b[3600:]))
        with self.assertRaises(ValueError):string_state(model,(Note('bad',0,1000,28,.4,'string-2'),),12000,BASS_TUNING,compiler)
        with self.assertRaises(ValueError):string_state(model,long,4100,BASS_TUNING,compiler)
