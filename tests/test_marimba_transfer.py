"""Shared graph compatibility, measurement conservation and frozen-study gates."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.struck_bar_response import EffectiveMode,StruckBarResponse,StruckBarRenderer,legacy_xylophone_response
from submediant.mallet_response_graph import ResponseParameters,MalletResponseRenderer
from submediant.marimba_transfer import MarimbaProfile,MarimbaStudyConfig,MarimbaStudy,MarimbaFeatures


class MarimbaTransferTests(unittest.TestCase):
    def test_legacy_adapter_preserves_all_branches_mallets_pruning_and_tails(self):
        for kind,parameter in (('level-only',0),('empirical-tilt',2),('contact-pulse',-3.5)):
            parameters=ResponseParameters(kind,parameter=parameter,relative_level_db=-2)
            for pitch in (65,83,108):
                for mallet in ('hardrubber','rosewood'):
                    with self.subTest(kind=kind,pitch=pitch,mallet=mallet):
                        expected=MalletResponseRenderer().render(parameters,pitch,mallet)
                        actual=StruckBarRenderer().render(legacy_xylophone_response(parameters,pitch,mallet))
                        np.testing.assert_array_equal(actual.samples,expected.samples)
                        np.testing.assert_array_equal(actual.contact,expected.contact)
                        for a,b in zip(actual.modes,expected.modes):np.testing.assert_array_equal(a,b)
                        self.assertEqual(len(actual.modes),len(expected.modes))

    def test_effective_modes_validate_and_actual_signals_sum(self):
        response=StruckBarResponse((EffectiveMode(220,.1,.3),EffectiveMode(880,-.02,.1)),.0003,'Synthetic test')
        renderer=StruckBarRenderer();a=renderer.render(response);b=renderer.render(response)
        np.testing.assert_array_equal(a.samples,b.samples)
        np.testing.assert_array_equal(a.samples,sum(a.modes))
        self.assertEqual(len(a.samples),len(renderer.kernels(response)[0])+7200-1)
        with self.assertRaises(ValueError):replace(response,contact_tau_seconds=0)
        with self.assertRaises(ValueError):replace(response,modes=())
        with self.assertRaises(ValueError):EffectiveMode(12000,.1,.2)

    def test_shared_graph_distinguishes_modal_priors(self):
        profile=MarimbaProfile('tuned-marimba',(1,.2,.1),(1,.3,.15),.0003,.15,0)
        tuned=profile.response(60);uniform=replace(profile,prior='uniform-beam').response(60)
        self.assertEqual(tuned.modes[1].frequency_hz/tuned.modes[0].frequency_hz,4)
        self.assertNotEqual(tuned.identity,uniform.identity)
        self.assertFalse(np.array_equal(StruckBarRenderer().render(tuned).samples,StruckBarRenderer().render(uniform).samples))

    def test_relative_partition_gain_invariance_late_decay_and_config_injection(self):
        calls=[]
        class Recording(StruckBarRenderer):
            def render(self,response):calls.append(response.identity);return super().render(response)
        class Custom(MarimbaStudyConfig):
            def get_struck_bar_renderer_class(self):return Recording
        study=get_injector(Custom()).inject(MarimbaStudy)
        response=MarimbaProfile('tuned-marimba',(1,.2,.1),(1,.3,.15),.0003,.15,0).response(60)
        samples=study.renderer.render(response).samples;self.assertEqual(len(calls),1)
        a=study.features.measure(samples,261.625565);b=study.features.measure(samples*.5,261.625565)
        np.testing.assert_allclose(a['absolute'],b['absolute'],rtol=0,atol=1e-14)
        np.testing.assert_allclose(a['relative'],b['relative'],rtol=0,atol=1e-14)
        self.assertAlmostEqual(sum(a['coverage']),1,places=13)
        self.assertAlmostEqual(b['rms_db']-a['rms_db'],20*np.log10(.5),places=12)
        slower=study.renderer.render(replace(response,modes=tuple(replace(m,t60_seconds=2) for m in response.modes))).samples
        self.assertGreater(study.features.measure(slower,261.625565)['late_db'][1],a['late_db'][1])

    def test_holdout_claim_is_exclusive_and_freeze_tampering_rejects(self):
        from scripts import marimba_study as script
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory);value=dict(protocol='test');value['freeze_sha256']=script.digest(value)
            script.save_new(output/'fit.freeze.json',value)
            with patch.object(script,'OUTPUT',output),patch.object(script,'inputs',return_value=dict(protocol='test')):
                self.assertEqual(script.checked_freeze(),value)
                script.save_new(output/'test-access.json',{})
                with patch('submediant.marimba_reference.read_marimba_scale',side_effect=AssertionError('Decoded holdout')):
                    with self.assertRaises(FileExistsError):script.evaluate()
                value['protocol']='changed';(output/'fit.freeze.json').write_text(json.dumps(value))
                with self.assertRaisesRegex(ValueError,'digest'):script.checked_freeze()


if __name__=='__main__':unittest.main()
