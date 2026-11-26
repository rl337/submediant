"""Causal, deterministic contact observations and opt-in candidate compatibility."""
from dataclasses import replace
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
import numpy as np
from pyiv import get_injector
from submediant.string_handling import StringSurface,StringHandlingProfile,StringHandlingRenderer
from submediant.guitar_candidate import GuitarPhysicsModel,GuitarCandidateFactory,GuitarCandidateOptions,HandlingGuitarPhysicsBank,GuitarPhysicsCompiler,TUNING
from submediant.instrument_candidate import CandidateConfig,CandidateFactory,InstrumentCandidate
from submediant.physical_modeler import PhysicalModelerConfig,PhysicalModeler,ModelingRequest
from submediant.performance_model import Note
from submediant.audio_component import BlockOptions


class StringHandlingTests(unittest.TestCase):
    def setUp(self):
        self.profile=StringHandlingProfile.electric_prior();self.renderer=StringHandlingRenderer()
        self.factory=get_injector(CandidateConfig()).inject(GuitarCandidateFactory)
    def notes(self):
        return (Note('a',0,18000,43,.7,'string-1'),Note('b',18000,4000,47,.65,'string-1'),
            Note('open',1000,4000,45,.6,'string-2'))
    def plan(self,notes,profile=None):return self.renderer.plan(profile or self.profile,notes,TUNING,.025)
    def test_gestures_and_surface_amplitudes(self):
        events=self.plan(self.notes())
        self.assertEqual([e.start for e in events if e.kind=='movement'],[18000])
        self.assertEqual([e.voice for e in events if e.kind=='open-rattle'],['string-2'])
        a,b,_=self.notes()
        for changed in (replace(b,pitch=a.pitch),replace(b,pitch=40),replace(b,voice='string-2'),replace(b,start_frame=a.end_frame+18001)):
            self.assertFalse(any(e.kind=='movement' for e in self.plan((a,changed))))
        self.assertFalse(any(e.kind=='movement' for e in self.plan((replace(a,pitch=40),replace(b,pitch=40)))))
        plain=replace(self.profile,strings=(StringSurface('plain-polymer',1.1684,.05),*self.profile.strings[1:]))
        wound_event=next(e for e in events if e.kind=='movement')
        plain_event=next(e for e in self.plan(self.notes(),plain) if e.kind=='movement')
        self.assertAlmostEqual(plain_event.amplitude/wound_event.amplitude,.05)
        self.assertEqual(wound_event.seed,plain_event.seed)
    def test_seed_rename_insertion_and_prefix(self):
        notes=self.notes();events=self.plan(notes)
        renamed=tuple(replace(n,id='renamed-'+n.id) for n in notes)
        self.assertEqual(events,self.plan(renamed))
        extra=Note('unrelated',500,400,64,.5,'string-6')
        self.assertEqual(events,tuple(e for e in self.plan((*notes,extra)) if e.voice!='string-6'))
        np.testing.assert_array_equal(self.renderer.window(events,0,18000),self.renderer.window(self.plan(notes[:1]+notes[2:]),0,18000))
        other=self.plan(notes,replace(self.profile,seed=338))
        self.assertFalse(np.array_equal(self.renderer.window(events,0,24000),self.renderer.window(other,0,24000)))
        self.assertEqual(self.plan((replace(notes[0],velocity=0),)),())
    def test_whole_block_repeat_zero_levels_and_tails(self):
        notes=self.notes();model=GuitarPhysicsModel(handling=self.profile);bank=self.factory.create(model);frames=26000
        whole=bank.process(notes,{},frames).outputs['out']
        for size in (33,127,257,2048):
            block=np.concatenate([b.outputs['out'] for b in bank.audio_blocks(notes,{},frames,BlockOptions(size))])
            np.testing.assert_array_equal(whole,block)
        np.testing.assert_array_equal(whole,self.factory.create(model).process(notes,{},frames).outputs['out'])
        zero=replace(model,handling=replace(self.profile,contact_level=0,movement_level=0,open_rattle_level=0))
        np.testing.assert_array_equal(self.factory.create(zero).process(notes,{},frames).outputs['out'],self.factory.create(replace(model,handling=None)).process(notes,{},frames).outputs['out'])
        # The handling support can outlast a short note's own release.
        short=replace(model,release_frames=24);note=Note('short',0,1,40,.7,'string-1')
        with self.assertRaises(ValueError):self.factory.create(short).process((note,),{},1600)
        signal=self.factory.create(short).process((note,),{},1807).outputs['out']
        self.assertTrue(np.isfinite(signal).all());self.assertNotEqual(float(abs(signal[300:]).sum()),0)
    def test_budgets_fail_before_noise_dsp(self):
        class Spy(StringHandlingRenderer):
            def window(self,*args):raise AssertionError('DSP before preflight')
        bank=HandlingGuitarPhysicsBank(GuitarPhysicsModel(handling=self.profile),GuitarPhysicsCompiler(),GuitarCandidateOptions(max_work=1),Spy())
        with self.assertRaises(ValueError):bank.process(self.notes(),{},26000)
        # Allow exactly the pitched-source work: handling must reject the total.
        dry=self.factory.create(GuitarPhysicsModel()).block_state(self.notes(),26000)
        dry_work=sum(length*len(modes) for _,modes,length in dry['entries'])
        bank=HandlingGuitarPhysicsBank(GuitarPhysicsModel(handling=self.profile),GuitarPhysicsCompiler(),GuitarCandidateOptions(max_work=dry_work),Spy())
        with self.assertRaisesRegex(ValueError,'Combined string/handling work'):bank.process(self.notes(),{},26000)
        class QuietModes(GuitarPhysicsCompiler):
            def modes(self,model,pitch):return (replace(super().modes(model,pitch)[0],velocity_coefficient=.001),)
        loud=replace(GuitarPhysicsModel(),output_scale=.05,release_frames=24,handling=replace(self.profile,contact_level=.5,open_rattle_level=.5,movement_level=.5))
        notes=tuple(Note(f'n-{voice}-{i}',i,1,pitch,1,f'string-{voice}') for voice,pitch in enumerate(TUNING,1) for i in range(8))
        bank=HandlingGuitarPhysicsBank(loud,QuietModes(),GuitarCandidateOptions(),Spy())
        with self.assertRaisesRegex(ValueError,'Combined string/handling headroom'):bank.process(notes,{},2000)
    def test_one_frame_blocks_and_independent_handling_density(self):
        model=GuitarPhysicsModel(release_frames=24,handling=self.profile)
        bank=self.factory.create(model);note=Note('short',0,1,40,.7,'string-1');frames=1807
        whole=bank.process((note,),{},frames).outputs['out']
        blocks=np.concatenate([b.outputs['out'] for b in bank.audio_blocks((note,),{},frames,BlockOptions(1))])
        np.testing.assert_array_equal(whole,blocks)
        quiet=replace(model,handling=replace(self.profile,contact_level=0,open_rattle_level=.001,movement_level=0))
        notes=tuple(Note(f'short-{i}',i*60,1,40,.5,'string-1') for i in range(32))
        with self.assertRaisesRegex(ValueError,'Handling tail density'):self.factory.create(quiet).process(notes,{},4000)
        for e in self.plan(self.notes()):
            if e.kind=='movement':self.assertLess(e.frequency+12000*(e.frames-1)/24000,12000)

    def test_strict_optional_serialization_derivation_and_backend_identity(self):
        plain=GuitarPhysicsModel();payload=plain.payload();self.assertNotIn('handling',payload)
        self.assertEqual(plain,GuitarPhysicsModel.parse(payload))
        with self.assertRaises(ValueError):GuitarPhysicsModel.parse(dict(payload,handling=None))
        with self.assertRaises(ValueError):replace(plain,handling=replace(self.profile,strings=self.profile.strings[:4]))
        modeler=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        base=ModelingRequest('handling','Handling test',plain,'Authored test','none','identity',40)
        derived=base.derive({'hypothesis':{'profile':{'handling':self.profile.payload()}}})
        self.assertNotIn('handling',base.payload()['hypothesis']['profile'])
        candidate,_=modeler.run(derived);self.assertEqual(candidate,InstrumentCandidate.parse(candidate.to_json()))
        self.assertIn(StringHandlingRenderer.implementation_id,candidate.runtime_identity)
        dry,_=modeler.run(base);self.assertNotIn(StringHandlingRenderer.implementation_id,dry.runtime_identity)
        class Alternate(StringHandlingRenderer):implementation_id='alternate-handling-test'
        class Config(CandidateConfig):
            def get_string_handling_renderer_class(self):return Alternate
        other=get_injector(Config()).inject(CandidateFactory)
        with self.assertRaises(ValueError):other.create_audio_component(candidate)
        other.create_audio_component(dry)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'candidate.json';path.write_text(candidate.to_json())
            result=subprocess.check_output([sys.executable,str(Path(__file__).with_name('runtime_instrument_candidate_probe.py')),str(path)],text=True)
            self.assertRegex(result.strip(),r'^[0-9a-f]{64}$')


if __name__=='__main__':unittest.main()
