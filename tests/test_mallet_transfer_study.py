"""Feature accounting and freeze gates for the controlled mallet experiment."""
from dataclasses import replace
import copy
import json
from pathlib import Path
import unittest
import numpy as np
from pyiv import get_injector
from submediant.mallet_response_graph import MODEL_KINDS,ResponseParameters,MalletResponseRenderer
from submediant.mallet_transfer_study import (TransferOptions,TransferFeatures,MalletHit,
    MalletTransferStudy,MalletTransferConfig,frozen_digest,validate_freeze)
from submediant.spectral_energy import BandAnalysisOptions,BandEnergyAnalyzer


class MalletTransferStudyTests(unittest.TestCase):
    def setUp(self):
        self.options=TransferOptions();self.analyzer=BandEnergyAnalyzer(BandAnalysisOptions())
        from submediant.instrument_timbre import InstrumentTimbreAnalyzer,TimbreOptions,TimbreAnalysisConfig
        self.features=TransferFeatures(self.analyzer,self.options,get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer));self.renderer=MalletResponseRenderer()
        self.study=MalletTransferStudy(self.options,self.features,self.renderer)

    def test_level_scaling_is_separate_from_conserved_shares(self):
        t=np.arange(12000)/24000;x=.2*np.sin(2*np.pi*523.25*t)
        a=self.features.measure(x,523.25);b=self.features.measure(x*.5,523.25)
        diagnostic=self.features.measure(x,523.25,diagnostics=True)
        np.testing.assert_array_equal(a.vector,diagnostic.vector)
        self.assertIsNone(a.timbre)
        self.assertIsNotNone(diagnostic.timbre)
        np.testing.assert_allclose(a.vector[:-1],b.vector[:-1],atol=1e-12,rtol=0)
        self.assertAlmostEqual(b.rms_db-a.rms_db,20*np.log10(.5))
        self.assertAlmostEqual(sum(a.coverage),1)
        self.assertAlmostEqual(float(a.relative_share.sum()),1)
        self.assertAlmostEqual(self.features.loss(b.vector-a.vector),.25*(20*np.log10(.5)/6)**2)

    def test_actual_graph_contrast_detects_contact_change(self):
        params=ResponseParameters('contact-pulse',parameter=-3.5)
        hits=[]
        for mallet in ('hardrubber','rosewood'):
            rendered=self.renderer.render(params,72,mallet).samples
            samples=np.zeros(12000);samples[:min(len(rendered),12000)]=rendered[:12000]
            hits.append(MalletHit(72,mallet,samples,self.renderer.mode_frequencies(params,72)[0],0))
        reference,anchors=self.study.paired_references(hits,(72,))
        true=self.study.metrics(params,reference,anchors,(72,))
        wrong=self.study.metrics(replace(params,kind='level-only',parameter=0),reference,anchors,(72,))
        self.assertAlmostEqual(true['mean_contrast_loss'],0,places=12)
        self.assertGreater(wrong['mean_contrast_loss'],.001)
        self.assertEqual(len(true['rows'][0]['relative_contrast_residual_pp']),11)
        self.assertEqual(true['rows'][0]['timbre']['reference'][0]['implementationId'],
            'submediant.onset-partial-band-diagnostics-v3')
        self.assertIn('energyContext',true['rows'][0]['timbre']['reference'][0])
        self.assertIsNone(self.study.predictions(params,(72,),anchors)[72,'hardrubber'].timbre)

    def test_freeze_rejects_code_data_protocol_and_parameter_changes(self):
        candidates={}
        for kind in MODEL_KINDS:
            params=ResponseParameters(kind,parameter=-4. if kind=='contact-pulse' else 0.)
            candidates[kind]=dict(parameters=params.to_dict(),parameter_identity=params.identity,
                validation=dict(mean_contrast_loss=0.,median_contrast_loss=0.,mean_rendition_loss=0.,
                    render_checks=dict(finite=True,unclipped=True,complete_convolution_support=True)))
        frozen=dict(protocol_sha256='protocol',code_sha256={'source':'code'},source_sha256={'audio':'pin'},
                    fit=dict(all_candidates_frozen=True,candidates=candidates))
        frozen['freeze_sha256']=frozen_digest(frozen)
        validate_freeze(frozen,'protocol',{'source':'code'},{'audio':'pin'})
        for args in (({},'protocol',{'source':'code'},{'audio':'pin'}),
                     (frozen,'changed',{'source':'code'},{'audio':'pin'}),
                     (frozen,'protocol',{'source':'changed'},{'audio':'pin'}),
                     (frozen,'protocol',{'source':'code'},{'audio':'changed'})):
            with self.subTest(args=args[1:]),self.assertRaises(ValueError):validate_freeze(*args)
        changed=copy.deepcopy(frozen);changed['fit']['candidates']['level-only']['parameters']['level']=.1
        changed['freeze_sha256']=frozen_digest(changed)
        with self.assertRaisesRegex(ValueError,'parameters'):validate_freeze(changed,'protocol',{'source':'code'},{'audio':'pin'})
        invalid=copy.deepcopy(frozen)
        invalid['fit']['candidates']['level-only']['validation']['render_checks']['unclipped']=False
        invalid['freeze_sha256']=frozen_digest(invalid)
        with self.assertRaisesRegex(ValueError,'validation renders'):validate_freeze(invalid,'protocol',{'source':'code'},{'audio':'pin'})

    def test_registered_protocol_matches_executed_feature_options(self):
        path=Path(__file__).resolve().parents[1]/'docs/inspiration/xylophone-mallet-transfer-v2.protocol.json'
        protocol=json.loads(path.read_text())
        self.assertEqual(tuple(protocol['training_pitches']),self.options.train)
        self.assertEqual(tuple(protocol['validation_pitches']),self.options.validation)
        self.assertEqual(tuple(protocol['test_pitches']),self.options.test)
        self.assertEqual(tuple(protocol['features']['relative_centers']),self.options.relative_centers)
        self.assertEqual(protocol['features']['absolute_centers_hz'],list(self.analyzer.options.centers_hz))
        self.assertEqual(protocol['segmentation']['peak_distance_frames'],12000)
        self.assertEqual(protocol['segmentation']['expected_peaks']['development'],12)
        self.assertEqual(protocol['segmentation']['expected_peaks']['test'],len(self.options.test))
        self.assertEqual(protocol['candidates'],list(MODEL_KINDS))

    def test_real_response_renderer_override_is_used(self):
        class Probe(MalletResponseRenderer):
            calls=0
            def render(self,*args):
                type(self).calls+=1;return super().render(*args)
        class Config(MalletTransferConfig):
            def get_response_renderer_class(self):return Probe
        study=get_injector(Config()).inject(MalletTransferStudy)
        params=ResponseParameters('level-only')
        study.predictions(params,(72,),{72:523.25})
        self.assertEqual(Probe.calls,2)


if __name__=='__main__':unittest.main()
