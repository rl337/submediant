"""Executable JSON-to-graph workflow, provenance boundaries and bounded fitting."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
import unittest
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from submediant.bar_auto_modeler import (ModelRequest,AcousticPrior,BarAutoModeler,AutoModelerConfig,AutoModelerOptions,UNKNOWN)
from submediant.sonic_model import SonicModel,SonicModelRenderer,SonicModelConfig


def request_data():
    return dict(format='submediant.bar-model-request',version=1,modelId='synthetic-bar',
        physicalModel=dict(family='undercut-elastic-bar',boundary='free-free',
            shape=dict(depth_fraction=.58,span_fraction=.64,flat_fraction=.25),
            shapeEvidence=dict(unit='fraction',classification='authored-prior',source='Synthetic test, not a physical measurement'),
            scalePolicy='declared-fundamental',unknownDimensions={key:None for key in UNKNOWN}),
        notes=[dict(pitch=60,fundamentalHz=260.,frequencyEvidence='Authored synthetic anchor',reference=None)],
        initialAcoustics=dict(gains=[1,.02,.01],t60_seconds=[1.2,.4,.2],contact_tau_seconds=.0001,level=.1),
        initialEvidence='Authored synthetic prior',maxEvaluations=40)


class AutoModelerTests(unittest.TestCase):
    def test_strict_request_and_derived_frequency_validation(self):
        d=request_data();request=ModelRequest(json.dumps(d));self.assertEqual(request.identity,ModelRequest(request.json).identity)
        for mutate in (lambda x:x.update(version=True),lambda x:x.update(executable='bad'),
                       lambda x:x['physicalModel'].update(family='string'),
                       lambda x:x['physicalModel']['unknownDimensions'].update(length=.5),
                       lambda x:x['initialAcoustics'].update(level=.5),lambda x:x['notes'].append(x['notes'][0])):
            bad=request_data();mutate(bad)
            with self.assertRaises(ValueError):ModelRequest(json.dumps(bad))
        with self.assertRaises(ValueError):ModelRequest(request.json.replace('"version":1','"version":1,"version":1'))
        d['physicalModel']['shape']=dict(depth_fraction=.8,span_fraction=.2,flat_fraction=.7)
        # Bounds alone don't authorize an unresolved mesh or out-of-band mode.
        service=get_injector(AutoModelerConfig()).inject(BarAutoModeler)
        d['notes'][0]['fundamentalHz']=600
        try:
            model,_=service.compile(ModelRequest(json.dumps(d)))
            self.assertTrue(all(m.frequency_hz<=11760 for m in model.notes[0].response.modes))
        except ValueError as exc:self.assertTrue('mesh' in str(exc) or 'frequency' in str(exc))

    def test_fit_improves_synthetic_target_and_runtime_is_portable(self):
        request=ModelRequest(json.dumps(request_data()));service=get_injector(AutoModelerConfig()).inject(BarAutoModeler)
        prior,_=service.compile(request);frequencies=[m.frequency_hz for m in prior.notes[0].response.modes]
        target=service.renderer.render(AcousticPrior((1,.15,.06),(1.,.6,.3),.0002,.16).response(frequencies)).samples
        reference=np.zeros(48000);reference[:min(48000,len(target))]=target[:48000]
        from scripts.auto_modeler import wav_file,read_clip
        with tempfile.TemporaryDirectory() as corpus:
            clip=Path(corpus)/'synthetic.wav';wav_file(clip,reference,4)
            clip_hash=sha256(clip.read_bytes()).hexdigest();data=request.data
            data['notes'][0]['reference']=dict(path=str(clip),sha256=clip_hash,source='Generated synthetic target',
                license='Original synthetic test data',processing='24 kHz mono PCM32, two seconds, no normalization')
            request=ModelRequest(json.dumps(data))
            model,report=service.fit(request,{60:read_clip(clip,clip_hash)})
        # The actual fitting file has now been removed, before saved playback.
        self.assertFalse(clip.exists())
        row=report['rows'][0];self.assertEqual(row['status'],'calibrated-in-sample')
        self.assertLess(row['fitted']['loss'],row['baseline']['loss']*.1)
        self.assertGreater(report['actual_residual_calls'],sum(t['nfev'] for t in row['trials']))
        runtime=get_injector(SonicModelConfig()).inject(SonicModelRenderer)
        actual=runtime.render(model,60)
        np.testing.assert_array_equal(runtime.render(model,60,.5),actual*.5)
        with self.assertRaises(ValueError):runtime.render(model,61)
        tampered=json.loads(model.to_json());tampered['notes'][0]['response']['modes'][0]['amplitude']*=.9
        with self.assertRaises(ValueError):SonicModel.parse(json.dumps(tampered))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'model.json';path.write_text(model.to_json())
            # No recordings exist here; block solver/optimizer/decoder imports.
            output=subprocess.check_output([sys.executable,str(Path(__file__).with_name('runtime_sonic_model_probe.py')),str(path)],text=True)
            self.assertEqual(json.loads(output)['60'],sha256(actual.astype('<f8').tobytes()).hexdigest())

    def test_budget_cancellation_and_config_substitution(self):
        calls=[]
        from submediant.struck_bar_response import StruckBarRenderer
        class Recording(StruckBarRenderer):
            def render(self,response):calls.append(1);return super().render(response)
        class TinyBudget(AutoModelerConfig):
            def get_auto_modeler_options(self):return AutoModelerOptions(max_residual_calls=1)
            def get_struck_bar_renderer_class(self):return Recording
        service=get_injector(TinyBudget()).inject(BarAutoModeler);request=ModelRequest(json.dumps(request_data()))
        prior,_=service.compile(request);samples=service.renderer.render(prior.notes[0].response).samples
        reference=np.zeros(48000);reference[:len(samples)]=samples
        model,report=service.fit(request,{60:reference})
        self.assertEqual(report['actual_residual_calls'],1);self.assertTrue(calls)
        self.assertEqual(report['rows'][0]['status'],'prior-retained-no-improvement')
        np.testing.assert_array_equal(service.renderer.render(model.notes[0].response).samples,samples)
        with self.assertRaises(InterruptedError):service.fit(request,{60:reference},cancel=lambda:True)
        with self.assertRaises(ValueError):service.fit(request,{})

    def test_reference_hash_and_format_gates_precede_fitting(self):
        from scripts.auto_modeler import read_clip
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'clip.wav'
            with wave.open(str(path),'wb') as out:
                out.setnchannels(1);out.setsampwidth(2);out.setframerate(24000)
                out.writeframes(np.zeros(48000,dtype='<i2').tobytes())
            correct=sha256(path.read_bytes()).hexdigest()
            self.assertEqual(read_clip(path,correct).shape,(48000,))
            with self.assertRaisesRegex(ValueError,'hash'):read_clip(path,'0'*64)
            with wave.open(str(path),'wb') as out:
                out.setnchannels(2);out.setsampwidth(2);out.setframerate(24000)
                out.writeframes(np.zeros(48000,dtype='<i2').tobytes())
            with self.assertRaisesRegex(ValueError,'mono'):read_clip(path,sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':unittest.main()
