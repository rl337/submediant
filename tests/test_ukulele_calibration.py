"""Calibration must exercise the native sound, with observation kept offline."""
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
from dataclasses import asdict
import json
import importlib.util
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from submediant.ukulele_calibration import (UkuleleCalibrationConfig,UkuleleCalibrationRenderer,
    UkuleleCalibrationFeatures,FRAMES)
from submediant.ukulele_profile import load_ukulele_profile
from submediant.ukulele_dsp import UkuleleStringBank,UkuleleStringCompiler,UkuleleBodyFactory
from submediant.ukulele_equipment import UkuleleDefinition
from submediant.performance_model import Note


class UkuleleCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.injector=get_injector(UkuleleCalibrationConfig())
        self.renderer=self.injector.inject(UkuleleCalibrationRenderer)
        self.features=self.injector.inject(UkuleleCalibrationFeatures)
        self.profile=load_ukulele_profile()

    def test_prefix_matches_native_and_physical_string_assignment(self):
        profile=self.profile;definition=UkuleleDefinition('uke','Test',level=1,profile=profile)
        bank=UkuleleStringBank(definition,self.injector.inject(UkuleleStringCompiler))
        note=Note('hit',0,72000,69,1,'string-4')
        source=bank.process((note,),{},73000).outputs['out']
        body=self.injector.inject(UkuleleBodyFactory).create(profile)
        native=body.process((),{'in':source},73000).outputs['out']
        response=self.renderer.render(profile,69)
        np.testing.assert_allclose(response,native[:FRAMES],atol=2e-12,rtol=0)
        for string in range(1,5):
            np.testing.assert_array_equal(response,self.renderer.render(profile,69,voice=f'string-{string}'))
        np.testing.assert_allclose(response,self.renderer.render(profile,69,440),atol=2e-12,rtol=0)

    def test_features_amplitude_invariant_conserve_coverage_and_detect_damping(self):
        wave=self.features.observe(self.renderer.render(self.profile,69));a=self.features.measure(wave,440)
        b=self.features.measure(wave*.3,440)
        np.testing.assert_allclose(a['vector'],b['vector'],atol=1e-14,rtol=0)
        np.testing.assert_allclose(a['coverage'].sum(axis=1),1,atol=1e-14,rtol=0)
        other=self.features.measure(self.features.observe(self.renderer.render(replace(self.profile,fundamental_t60_seconds=.6),69)),440)
        self.assertGreater(np.linalg.norm(a['vector']-other['vector']),.05)
        self.assertEqual(a['absolute'].shape,(5,11));self.assertEqual(a['relative'].shape,(5,11))

    def test_observation_does_not_mutate_native(self):
        raw=self.renderer.render(self.profile,60);original=raw.copy()
        self.features.observe(raw)
        np.testing.assert_array_equal(raw,original)
        with self.assertRaises(ValueError):self.renderer.render(self.profile,60,300)

    @unittest.skipUnless(importlib.util.find_spec('soundfile'),'optional research decoder unavailable')
    def test_decoder_rejects_oversized_header_before_read(self):
        from scripts import ukulele_fit_study as study
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'samples').mkdir();(root/'samples/C4.flac').write_bytes(b'header')
            source=MagicMock(channels=1,samplerate=48000,frames=384001,format='FLAC')
            context=MagicMock();context.__enter__.return_value=source
            with patch.object(study,'DATA',root),patch('soundfile.SoundFile',return_value=context):
                with self.assertRaisesRegex(ValueError,'header'):study.decode_reference(60)
            source.read.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('soundfile'),'optional research decoder unavailable')
    def test_decoder_extracts_fixed_synthetic_anchor(self):
        import soundfile as sf
        from scripts import ukulele_fit_study as study
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'samples').mkdir()
            hz=440*2**(-9/12);t=np.arange(72000)/48000
            wave=.1*np.sin(2*np.pi*hz*t)*np.exp(-5*t)
            sf.write(root/'samples/C4.flac',wave,48000,subtype='PCM_24')
            with patch.object(study,'DATA',root):samples,record=study.decode_reference(60)
            self.assertEqual(samples.shape,(FRAMES,));self.assertLess(abs(record['cents']),.1)

    def test_selection_uses_development_only_and_excludes_nonconverged(self):
        from scripts import ukulele_fit_study as study
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            (output/'protocol.json').write_text(json.dumps(dict(baselineProfile=asdict(self.profile))))
            results=[]
            for count,success in ((4,True),(4,True),(12,False),(12,True)):
                results.append(SimpleNamespace(x=np.full(count,.5),success=success,message='fixture',nfev=1,active_mask=np.zeros(count)))
            metric=lambda loss:dict(meanLoss=loss,rows=[dict(pitch=p,loss=loss) for p in (62,69,77)])
            measurements=[metric(v) for v in (.1,.1,.09,.09,.08,.08,.001,.001,.07,.2)]
            with patch.object(study,'OUTPUT',output),patch.object(study,'references',return_value={}) as references,patch.object(study,'services',return_value=(None,None)),patch.object(study,'measurements',side_effect=measurements),patch('scipy.optimize.least_squares',side_effect=results):
                study.fit()
            selected=json.loads((output/'selection.json').read_text())
            self.assertEqual(selected['selected'],'source-1')
            self.assertNotIn('body-0',selected['eligible']);self.assertNotIn('body-1',selected['eligible'])
            self.assertEqual([call.args for call in references.call_args_list],[('train',),('validation',)])

    def test_fit_cannot_run_after_test_access(self):
        from scripts import ukulele_fit_study as study
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory);(output/'test-opened.json').write_text('{}')
            with patch.object(study,'OUTPUT',output),patch.object(study,'references') as references:
                with self.assertRaisesRegex(ValueError,'already frozen'):study.fit()
            references.assert_not_called()


if __name__=='__main__':unittest.main()
