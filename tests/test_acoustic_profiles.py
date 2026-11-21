"""Production acoustic ports reproduce Dot's independent reference algorithms."""
from dataclasses import replace
import importlib.util,json,sys,tracemalloc,unittest
from pathlib import Path
import numpy as np
from submediant.percussion_profiles import ROCK_PROFILES,DensePlateProfile
from submediant.percussion_preparation import AcousticPreparation,PreparationOptions
ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'docs/inspiration/drum-synthesis-study'


def reference(relative,name):
    path=STUDY/relative;spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    prior=sys.path[:];sys.path.insert(0,str(path.parent))
    try: spec.loader.exec_module(module)
    finally: sys.path[:]=prior
    return module


class AcousticProfileTests(unittest.TestCase):
    def test_all_voice_targets_at_multiple_strengths(self):
        cymbal=reference('validated_cymbals/cymbal_model.py','reference_cymbal')
        tom=reference('validated_toms/tom.py','reference_tom')
        kick=reference('cymbal_amen_tune/kick_learned.py','reference_kick')
        snare=reference('cymbal_amen_tune/snare_optimized.py','reference_snare')
        hat=reference('cymbal_fit/fit_band_probe.py','reference_hat')
        profiles=json.loads((STUDY/'validated_toms/fit.json').read_text())
        cases=[('crash',ROCK_PROFILES.crash,lambda v:cymbal.synthesize('crash',v,338)),
               ('ride',ROCK_PROFILES.ride,lambda v:cymbal.synthesize('ride',v,338)),
               ('high',ROCK_PROFILES.high_tom,lambda v:tom.synth(profiles['htom_center'],v,'both',338)),
               ('low',ROCK_PROFILES.low_tom,lambda v:tom.synth(profiles['ltom_center'],v,'both',338)),
               ('kick',ROCK_PROFILES.kick,lambda v:kick.synthesize(338,v)),
               ('snare',ROCK_PROFILES.snare,lambda v:snare.synthesize(338,v)),
               ('closed',ROCK_PROFILES.hat.closed,lambda v:hat.Probe('hhc',338).synthesize(ROCK_PROFILES.hat.closed.coefficients)*(v/.8)),
               ('open',ROCK_PROFILES.hat.opened,lambda v:hat.Probe('hho',338).synthesize(ROCK_PROFILES.hat.opened.coefficients)*(v/.8))]
        compiler=AcousticPreparation(PreparationOptions())
        for name,profile,render in cases:
            for strength in (.24,.56,.88):
                with self.subTest(name=name,strength=strength):
                    expected=render(strength);actual=compiler.render(profile,338,strength).total()
                    self.assertEqual(len(actual),len(expected))
                    np.testing.assert_allclose(actual,expected,atol=2e-12,rtol=0)
        for strength in (.24,.56,.88):
            with self.subTest(voice='ghost',strength=strength):
                np.testing.assert_allclose(compiler.render(ROCK_PROFILES.snare,338,strength,ghost=True).total(),snare.synthesize(338,strength,ghost=True),atol=2e-12,rtol=0)

    def test_strength_changes_shape_and_ghost_is_independent_of_strength(self):
        compiler=AcousticPreparation(PreparationOptions())
        for profile in (ROCK_PROFILES.crash,ROCK_PROFILES.ride,ROCK_PROFILES.high_tom,ROCK_PROFILES.low_tom):
            with self.subTest(profile=profile.id):
                soft=compiler.render(profile,123,.24).total();hard=compiler.render(profile,123,.88).total()
                self.assertFalse(np.allclose(soft/np.linalg.norm(soft),hard/np.linalg.norm(hard)))
                self.assertFalse(np.any(compiler.render(profile,123,0).total()))
        normal=compiler.render(ROCK_PROFILES.snare,123,.56).total();ghost=compiler.render(ROCK_PROFILES.snare,123,.56,ghost=True).total()
        self.assertFalse(np.allclose(normal/np.linalg.norm(normal),ghost/np.linalg.norm(ghost)))

    def test_profile_validation_precision_and_workspace_guard(self):
        self.assertEqual(ROCK_PROFILES.high_tom.fundamental,181.640625)
        for values in (dict(base=((0,),)),dict(attack=(float('nan'),)*5),dict(frames=120001)):
            with self.subTest(values=values),self.assertRaises(ValueError): replace(ROCK_PROFILES.crash,**values)
        with self.assertRaisesRegex(ValueError,'workspace'):
            AcousticPreparation(PreparationOptions(scratch_bytes=1024)).render(ROCK_PROFILES.crash,0,.5)
        tracemalloc.start()
        try:
            AcousticPreparation(PreparationOptions()).render(ROCK_PROFILES.crash,0,.5)
            _,peak=tracemalloc.get_traced_memory();self.assertLess(peak,PreparationOptions().scratch_bytes)
        finally: tracemalloc.stop()
