"""Common lifecycle boundaries, genuine fitting and corpus-independent playback."""
from dataclasses import replace,asdict
from pathlib import Path
from hashlib import sha256
import json
import tempfile
import subprocess
import sys
from unittest.mock import patch
import unittest
import numpy as np
from pyiv import get_injector
from submediant.physical_modeler import (ModelingRequest,ModelingCorpus,CorpusEntry,PhysicalModeler,PhysicalModelerConfig,ModelingOptions)
from submediant.instrument_candidate import InstrumentCandidate,CandidateFactory,CandidateConfig,CandidatePlaybackOptions
from submediant.performance_model import Note
from submediant.audio_component import AudioBlock
from submediant.bar_auto_modeler import ModelRequest,AcousticPrior
from submediant.sonic_model import SonicModel,SonicNote
from submediant.marimba_profile import response_frames
from scripts.auto_modeler import wav_file

ROOT=Path(__file__).resolve().parents[1]

def request(family):return ModelingRequest.parse((ROOT/f'examples/instruments/modeler-{family}.json').read_text())

def entry(path,pitch,voice,f0,role='train'):
    return CorpusEntry(path.stem,path.name,sha256(path.read_bytes()).hexdigest(),pitch,voice,f0,role,
        'Synthetic test signal','Original synthetic data','Explicit onset-aligned24k PCM32; no normalization','Synthetic development data')


class PhysicalModelerTests(unittest.TestCase):
    def test_both_families_prior_reload_and_fresh_components(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        factory=get_injector(CandidateConfig()).inject(CandidateFactory)
        for family in ('bar','ukulele'):
            with self.subTest(family=family):
                candidate,report=service.run(request(family));restored=InstrumentCandidate.parse(candidate.to_json())
                self.assertEqual(candidate,restored);self.assertEqual(report['comparisons'],[])
                if family=='bar':
                    row=candidate.model.notes[0];note=Note('n',0,2400,row.pitch,.7,f'bar-{row.pitch}');frames=response_frames(row.response)
                else:
                    note=Note('n',0,2400,67,.7,'string-1');frames=2400+factory.create_equipment_definition(candidate,'u','U').tail_frames
                a=factory.create_audio_component(candidate);b=factory.create_audio_component(restored)
                self.assertIsNot(a,b)
                samples=a.process((note,),{},frames).outputs['out']
                np.testing.assert_array_equal(samples,b.process((note,),{},frames).outputs['out'])
                with tempfile.TemporaryDirectory() as directory:
                    path=Path(directory)/'candidate.json';path.write_text(candidate.to_json())
                    result=subprocess.check_output([sys.executable,str(ROOT/'tests/runtime_instrument_candidate_probe.py'),str(path)],text=True)
                    self.assertEqual(result.strip(),sha256(samples.astype('<f8').tobytes()).hexdigest())
                if family=='ukulele':
                    from submediant.ukulele_equipment import UkuleleDefinition
                    native=service.factory.ukulele.create(UkuleleDefinition('native','Native',level=1,profile=candidate.model))
                    np.testing.assert_array_equal(native.process((note,),{},frames).outputs['out'],samples)
                bad=json.loads(candidate.to_json());bad['qualification']='tampered'
                with self.assertRaises(ValueError):InstrumentCandidate.parse(json.dumps(bad))
    def test_sparse_bars_block_parity_and_conversion_gate(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);candidate,_=service.run(request('bar'));factory=service.factory
        row=candidate.model.notes[0];notes=(Note('a',0,100,row.pitch,.4,f'bar-{row.pitch}'),Note('b',200,100,row.pitch,.3,f'bar-{row.pitch}'))
        frames=response_frames(row.response)+200;component=factory.create_audio_component(candidate)
        expected=component.process(notes,{},frames).outputs['out'];state=component.block_state(notes,frames)
        try:actual=np.concatenate([component.process_block(notes,{},AudioBlock(start,min(127,frames-start),frames),state).outputs['out'] for start in range(0,frames,127)])
        finally:component.release_block_state(state)
        np.testing.assert_array_equal(actual,expected)
        with self.assertRaises(ValueError):factory.create_equipment_definition(candidate,'bar','Bar')
        with self.assertRaises(ValueError):component.process((replace(notes[0],pitch=49,voice='bar-49'),),{},frames)
        with self.assertRaises(ValueError):component.process(notes,{},frames-1)
    def test_complete_bar_native_conversion(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        r=request('bar');d=r.hypothesis.data
        d['notes']=[dict(pitch=p,fundamentalHz=440*2**((p-69)/12),frequencyEvidence='Synthetic tuning',reference=None) for p in range(48,72)]
        candidate,_=service.run(replace(r,hypothesis=ModelRequest(json.dumps(d))))
        definition=service.factory.create_equipment_definition(candidate,'m','M')
        self.assertEqual(definition.pitches,tuple(range(48,72)))
        self.assertEqual(definition.profile.model,candidate.model)
        from submediant.marimba_dsp import MarimbaFactory,MarimbaKernelProvider,MarimbaResponseRenderer,MarimbaPreparationOptions
        native=MarimbaFactory(MarimbaKernelProvider(MarimbaResponseRenderer(),MarimbaPreparationOptions())).create(definition)
        row=candidate.model.notes[0];notes=(Note('n',0,100,row.pitch,.7,f'bar-{row.pitch}'),);frames=response_frames(row.response)
        np.testing.assert_array_equal(native.process(notes,{},frames).outputs['out'],service.factory.create_audio_component(candidate).process(notes,{},frames).outputs['out'])
    def test_reserved_never_opens_and_evaluation_does_not_fit(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);r=request('bar')
        reserved=CorpusEntry('reserved','absent.wav','0'*64,48,'bar-48',130.8127826502993,'reserved','Unknown','Unresolved','Unknown','Reserved')
        candidate,report=service.run(r,ModelingCorpus((reserved,)),Path('/nonexistent'))
        self.assertEqual(len(report['reserved']),1)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'synthetic.wav';row=candidate.model.notes[0]
            native=service.bars.renderer.render(row.response).samples;values=np.zeros(48000);values[:min(len(native),48000)]=native[:48000]
            wav_file(path,values,4);e=entry(path,48,'bar-48',r.hypothesis.data['notes'][0]['fundamentalHz'],'evaluation')
            evaluated,report=service.run(r,ModelingCorpus((e,reserved)),path.parent)
            self.assertEqual(evaluated.identity,candidate.identity);self.assertEqual(len(report['comparisons']),1)
            with self.assertRaises(ValueError):service.run(replace(r,method='bar-acoustics-v1'),ModelingCorpus((e,)),path.parent)
            with self.assertRaises(ValueError):ModelingCorpus((e,replace(e,id='other',role='train')))
    def test_actual_bar_fit_improves_and_preserves_untrained_notes(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);r=replace(request('bar'),method='bar-acoustics-v1')
        prior,_=service.compile(r);row=prior.notes[0]
        target=service.bars.renderer.render(AcousticPrior((1,.15,.06),(1.,.6,.3),.0002,.16).response([m.frequency_hz for m in row.response.modes])).samples
        values=np.zeros(48000);values[:min(48000,len(target))]=target[:48000]
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'train.wav';wav_file(path,values,4)
            e=entry(path,row.pitch,f'bar-{row.pitch}',r.hypothesis.data['notes'][0]['fundamentalHz'])
            candidate,report=service.run(r,ModelingCorpus((e,)),path.parent)
        self.assertLess(report['comparisons'][0]['candidate']['loss'],report['comparisons'][0]['baseline']['loss']*.2)
        self.assertEqual(candidate.model.notes[1:],prior.notes[1:])
        self.assertGreater(report['fit']['actual_residual_calls'],0)
    def test_actual_string_source_fit_and_fixed_body(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        r=replace(request('ukulele'),method='ukulele-source-v1')
        target=replace(r.hypothesis,pluck_fraction=.28,contact_width=.06,fundamental_t60_seconds=1.2,damping_slope=.04)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'train.wav';wav_file(path,service.strings.render(target,67,voice='string-1'),4)
            e=entry(path,67,'string-1',440*2**((67-69)/12))
            candidate,report=service.run(r,ModelingCorpus((e,)),path.parent)
        self.assertLess(report['comparisons'][0]['candidate']['loss'],report['comparisons'][0]['baseline']['loss']*.2)
        self.assertEqual(candidate.model.body_modes,r.hypothesis.body_modes)
        self.assertEqual(candidate.model.force_scale,r.hypothesis.force_scale)
    def test_seed_derive_is_flattened_and_does_not_change_source(self):
        from scripts.physical_modeler import seed
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'seed.json';seed('ukulele',path)
            base=ModelingRequest.parse(path.read_text());before=base.to_json()
            derived=base.derive(dict(id='softer-uke',hypothesis=dict(profile=dict(contact_width=.08))))
            self.assertEqual(base.to_json(),before)
            self.assertEqual(derived.hypothesis.contact_width,.08)
            self.assertEqual(derived.hypothesis.body_modes,base.hypothesis.body_modes)
            self.assertEqual(ModelingRequest.parse(derived.to_json()),derived)
            candidate,report=service.run(derived)
            self.assertTrue(any(p['origin']=='authored-override' and p['path'].endswith('contact_width') for p in report['parameter_provenance']))
            self.assertTrue(any(p['origin']=='inherited' for p in report['parameter_provenance']))
            second=derived.derive(dict(id='another-uke'))
            self.assertIsNone(json.loads(second.derivation.base_json)['derivation'])
            bad=derived.payload();bad['hypothesis']['profile']['contact_width']=.05
            with self.assertRaises(ValueError):ModelingRequest.parse(json.dumps(bad))
            with self.assertRaises(ValueError):base.derive(dict(hypothesis=dict(profile=dict(imaginary_physics=2))))
            with self.assertRaises(ValueError):base.derive(dict(hypothesis=dict(profile=dict(contact_width=1))))
            path=Path(directory)/'marimba.json';seed('marimba',path)
            base=ModelingRequest.parse(path.read_text());self.assertIsInstance(base.hypothesis,SonicModel)
            notes=base.payload()['hypothesis']['model']['notes']
            notes[0]['response']['modes'][0]['t60_seconds']*=.9
            changed=base.derive(dict(id='shorter-marimba',hypothesis=dict(model=dict(notes=notes))))
            self.assertNotEqual(changed.hypothesis.identity,base.hypothesis.identity)
            self.assertEqual(changed.hypothesis.notes[1:],base.hypothesis.notes[1:])
            candidate,report=service.run(changed)
            self.assertIn('geometry unknown',report['physics']['frequency_policy'])
    def test_effective_bar_fit_and_budget_fallback(self):
        from submediant.marimba_profile import load_marimba_profile
        class Limited(PhysicalModelerConfig):
            def get_modeling_options(self):return ModelingOptions(max_residual_calls=1)
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        profile=load_marimba_profile();r=ModelingRequest('effective','Effective seed',profile.model,'Inherited effective model, unknown geometry','effective-bar-acoustics-v1','identity',40)
        row=profile.model.notes[0]
        target=service.bars.renderer.render(AcousticPrior((1,.15,.06),(1.,.6,.3),.0002,.16).response([m.frequency_hz for m in row.response.modes])).samples
        values=np.zeros(48000);values[:min(48000,len(target))]=target[:48000]
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'train.wav';wav_file(path,values,4)
            e=entry(path,row.pitch,f'bar-{row.pitch}',row.response.modes[0].frequency_hz);corpus=ModelingCorpus((e,))
            candidate,report=service.run(r,corpus,path.parent)
            self.assertLess(report['comparisons'][0]['candidate']['loss'],report['comparisons'][0]['baseline']['loss'])
            self.assertEqual(candidate.model.notes[1:],profile.model.notes[1:])
            fallback,report=get_injector(Limited()).inject(PhysicalModeler).run(r,corpus,path.parent)
            self.assertEqual(fallback.model,profile.model)
            self.assertEqual(report['fit']['actual_residual_calls'],1)
    def test_cli_bundle_audit_and_no_corpus_playback(self):
        from scripts.physical_modeler import build,audit,audition
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'request.json';source.write_text(request('bar').to_json())
            build(source,root/'run');audit(root/'run');source.unlink()
            audition(root/'run/candidate.json',root/'audition.wav')
            self.assertGreater((root/'audition.wav').stat().st_size,100)
            with self.assertRaises(ValueError):build(ROOT/'examples/instruments/modeler-bar.json',root/'run')
            (root/'run/analysis.txt').write_text('tampered')
            with self.assertRaises(ValueError):audit(root/'run')

    def test_spooling_and_cancelled_block_iterator_release_state(self):
        from submediant.audio_component import BlockOptions
        from submediant.signal_spool import SignalStoreBuilder,SpoolOptions
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);candidate,_=service.run(request('bar'))
        component=service.factory.create_audio_component(candidate);row=candidate.model.notes[0]
        notes=(Note('n',0,100,row.pitch,.7,f'bar-{row.pitch}'),);frames=response_frames(row.response)
        expected=component.process(notes,{},frames).outputs['out']
        with SignalStoreBuilder(SpoolOptions(cache_samples=512,chunk_samples=128,read_samples=127)) as builder:
            builder.add_windows('out',(block.outputs['out'] for block in component.audio_blocks(notes,{},frames,BlockOptions(257))),frames)
            with builder.finish() as store:np.testing.assert_array_equal(store['out'][:],expected)
        states=[];original=component.release_block_state
        def release(state):original(state);states.append(state)
        with patch.object(component,'release_block_state',side_effect=release):
            blocks=component.audio_blocks(notes,{},frames,BlockOptions(127));next(blocks);blocks.close()
        self.assertEqual(states,[{}])
    def test_unsupported_effective_fit_and_duplicate_reference_preflight(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);candidate,_=service.run(request('bar'))
        row=candidate.model.notes[0];bad=replace(row,response=replace(row.response,modes=(row.response.modes[0],)))
        model=replace(candidate.model,notes=(bad,))
        r=ModelingRequest('effective','Unsupported fit seed',model,'Unknown geometry','effective-bar-acoustics-v1','identity',40)
        e=CorpusEntry('train','absent.wav','0'*64,row.pitch,f'bar-{row.pitch}',row.response.modes[0].frequency_hz,'train','Synthetic','Original','Aligned','Development')
        with patch.object(service.reader,'read',side_effect=AssertionError('Reference opened')):
            with self.assertRaisesRegex(ValueError,'three modes'):service.run(r,ModelingCorpus((e,)),Path('/absent'))
            with self.assertRaisesRegex(ValueError,'one training clip'):service.run(replace(r,hypothesis=candidate.model),ModelingCorpus((e,replace(e,id='duplicate'))),Path('/absent'))
        # Audition still accepts this one-mode model.
        sparse=replace(candidate,model=model)
        service.factory.create_audio_component(sparse).process((Note('n',0,100,row.pitch,.7,f'bar-{row.pitch}'),),{},response_frames(bad.response))
    def test_failed_run_is_not_complete_and_original_profiles_stay_unchanged(self):
        from scripts.physical_modeler import build,audit
        paths=[ROOT/'examples/instruments/modeler-ukulele.json',ROOT/'src/submediant/data/marimba/register-v2.json',ROOT/'src/submediant/data/ukulele/effective-v1.json']
        before={p:sha256(p.read_bytes()).hexdigest() for p in paths}
        base=request('ukulele');derived=base.derive(dict(id='changed',hypothesis=dict(profile=dict(contact_width=.08))))
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);candidate,_=service.run(derived)
        saved=candidate.to_json();note=Note('n',0,2400,67,.7,'string-1')
        service.factory.create_audio_component(candidate).process((note,),{},2400+service.factory.create_equipment_definition(candidate,'u','U').tail_frames)
        self.assertEqual(saved,candidate.to_json());self.assertEqual(before,{p:sha256(p.read_bytes()).hexdigest() for p in paths})
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'request.json';source.write_text(replace(base,method='ukulele-source-v1').to_json())
            with self.assertRaises(ValueError):build(source,root/'failed')
            self.assertFalse((root/'failed/complete.json').exists())
            self.assertTrue((root/'failed/failed.json').exists())
            with self.assertRaises(ValueError):audit(root/'failed')

    def test_injection_identity_budget_and_strict_request(self):
        from submediant.struck_bar_response import StruckBarRenderer
        calls=[]
        class Renderer(StruckBarRenderer):
            implementation_id='test.actual-candidate-renderer'
            def render(self,response):calls.append(1);return super().render(response)
        class Custom(PhysicalModelerConfig):
            def get_struck_bar_renderer_class(self):return Renderer
            def get_candidate_playback_options(self):return CandidatePlaybackOptions(max_kernel_frames=1)
        service=get_injector(Custom()).inject(PhysicalModeler);candidate,_=service.run(request('bar'))
        self.assertIn(Renderer.implementation_id,candidate.runtime_identity)
        note=Note('n',0,100,48,.7,'bar-48')
        with self.assertRaises(ValueError):service.factory.create_audio_component(candidate).process((note,),{},48000)
        self.assertEqual(calls,[])
        with self.assertRaises(ValueError):get_injector(CandidateConfig()).inject(CandidateFactory).create_audio_component(candidate)
        with self.assertRaises(InterruptedError):service.run(request('bar'),cancel=lambda:True)
        d=request('ukulele').payload();d['hypothesis']['dimensions']['length_m']=.4
        with self.assertRaises(ValueError):ModelingRequest.parse(json.dumps(d))
        with self.assertRaises(ValueError):ModelingRequest.parse(request('bar').to_json().replace('"version":1','"version":true'))


if __name__=='__main__':unittest.main()
