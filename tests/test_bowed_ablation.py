"""Factor isolation and exact endpoint replay for bowed source/body ablations."""
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.bowed_ablation import (SourceLaw,BodyLaw,AblationState,BowedAblationCompiler,BowedAblationModel,BowedAblationFactory,BowedAblationConfig,combine_models,parse_ablation_candidate)
from submediant.bowed_physics import scratch_model,definition,TUNINGS,PhysicsHarmonicSource
from submediant.geometry_first_bowed import GeometryFirstDescription,GeometryFirstCompiler,GeometryFirstHarmonicSource
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.instrument_description import canonical_json
from scripts.bowed_end_to_end_study import ComparisonStudyConfig
from scripts.expanded_bowed_study import render
from scripts.bowed_ablation_study import AblationStudyConfig
ROOT=Path(__file__).resolve().parents[1]

class BowedAblationTests(unittest.TestCase):
    def description(self,family):return GeometryFirstDescription.parse((ROOT/'examples/instruments/geometry-first-bowed'/f'{family}.json').read_text())
    def test_endpoint_pcm_and_source_body_isolation(self):
        compiler=BowedAblationCompiler(GeometryFirstCompiler())
        old=get_injector(ComparisonStudyConfig()).inject(BowedInstrumentFactory)
        new=get_injector(AblationStudyConfig()).inject(BowedInstrumentFactory)
        for family in TUNINGS:
            d=self.description(family);naive=scratch_model(family);physical=GeometryFirstCompiler().compile(d)
            models={(s,b):compiler.compile(AblationState.initial(d,s,b)) for s in SourceLaw for b in BodyLaw}
            for articulation in ('arco','pizz'):
                row=dict(source='iowa',family=family,string='G',pitch=60 if family!='cello' else 48,dynamic='ff',articulation=articulation)
                np.testing.assert_array_equal(render(old,naive,row),render(new,models[SourceLaw.LEGACY,BodyLaw.AUTHORED],row))
                np.testing.assert_array_equal(render(old,physical,row),render(new,models[SourceLaw.STOPPED,BodyLaw.PHYSICAL],row))
                np.testing.assert_array_equal(render(old,naive,row),render(new,naive,row))
                np.testing.assert_array_equal(render(old,physical,row),render(new,physical,row))
            for body in BodyLaw:
                a,b=[models[s,body] for s in SourceLaw]
                self.assertEqual(a.resolved_profile.modes,b.resolved_profile.modes)
                self.assertEqual(a.body_gain,b.body_gain)
            for source in SourceLaw:
                a,b=[models[source,body] for body in BodyLaw]
                for field in ('bow_fraction','contact_width','rolloff','damping','pluck_fraction','source_law'):self.assertEqual(getattr(a,field),getattr(b,field))
    def test_strict_snapshot_and_frozen_donor_ownership(self):
        naive=replace(scratch_model('violin'),bow_fraction=.17,body_scale=1.1,body_gain=.2)
        physical=GeometryFirstCompiler().compile(replace(self.description('violin'),body_gain=.7))
        for source in (naive,physical):
            for body in (naive,physical):
                model=combine_models(source,body)
                self.assertEqual(model.body_gain,body.body_gain);self.assertEqual(model.resolved_profile.modes,body.resolved_profile.modes)
                self.assertEqual(model.bow_fraction,source.bow_fraction);self.assertEqual(model.contact_width,source.contact_width)
                self.assertEqual(parse_ablation_candidate(canonical_json(model.payload())),model)
                raw=model.payload();raw['unknown']=1
                with self.assertRaises(ValueError):BowedAblationModel.parse(canonical_json(raw))
        with self.assertRaises(ValueError):combine_models(naive,scratch_model('viola'))
        with self.assertRaises(ValueError):combine_models(naive,replace(physical,profile=replace(physical.profile,spectral=(1.,)*13)))
        with self.assertRaises(ValueError):replace(combine_models(physical,naive),bow_fraction=.29)
        with self.assertRaises(ValueError):replace(combine_models(naive,physical),source_law='anything')
    def test_active_bounds_and_inactive_controls(self):
        compiler=BowedAblationCompiler(GeometryFirstCompiler());d=self.description('violin')
        for source in SourceLaw:
            for body in BodyLaw:
                state=AblationState.initial(d,source,body);self.assertEqual(len(state.bounds),6)
                names={name for name,lo,hi in state.bounds}
                self.assertEqual('body_scale' in names,body is BodyLaw.AUTHORED)
                self.assertEqual('bow_distance_mm' in names,source is SourceLaw.STOPPED)
                inactive=replace(state,**({'bow_fraction':.2,'contact_width':.04} if source is SourceLaw.STOPPED else {'bow_distance_mm':30.,'contact_footprint_mm':2.}))
                self.assertEqual(compiler.compile(state),compiler.compile(inactive))
    def test_injected_compiler_override(self):
        class Sentinel(BowedAblationCompiler):pass
        class Custom(AblationStudyConfig):
            def get_ablation_compiler_class(self):return Sentinel
        self.assertIsInstance(get_injector(Custom()).inject(BowedAblationCompiler),Sentinel)

    def test_factorial_contrasts(self):
        from scripts.bowed_ablation_study import contrasts
        self.assertEqual(contrasts({'x00':10.,'x01':8.,'x10':7.,'x11':4.},'x'),
            dict(source_on_authored=-3.,source_on_physical=-4.,body_on_legacy=-2.,body_on_stopped=-3.,interaction=-1.))

    def test_runtime_snapshot_rejects_generic_fit(self):
        model=combine_models(scratch_model('violin'),scratch_model('violin'))
        with self.assertRaises(ValueError):_ = model.bounds

    def test_nonfinite_audio_features_and_loss_fail_explicitly(self):
        from scripts.bowed_ablation_study import recording_loss
        with self.assertRaises(ValueError):recording_loss(None,np.array([np.nan]),np.array([1.]),440.)
        with patch('scripts.bowed_ablation_study.features',return_value=np.array([np.nan])):
            with self.assertRaises(ValueError):recording_loss(None,np.array([1.]),np.array([1.]),440.)
        with patch('scripts.bowed_ablation_study.features',return_value=np.array([1.])):
            self.assertEqual(recording_loss(None,np.array([1.]),np.array([2.]),440.),1.)
