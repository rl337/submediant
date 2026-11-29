"""Independent finite-response checks and explicit availability semantics."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.sympathetic_resonance import (ResonanceMode,ResonanceRoute,ResonanceReceiver,ResonanceProfile,ResonanceControl,ResonanceOptions,SympatheticResonance)
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.instrument_candidate import CandidateConfig,CandidateFactory,InstrumentCandidate
from submediant.physical_modeler import ModelingRequest,PhysicalModelerConfig,PhysicalModeler
from submediant.performance_model import Note
from submediant.audio_component import AudioBlock,BlockOptions


def profile(stage='guitar-pre-electrical',gain=.2,opened=True):
    return ResonanceProfile((ResonanceReceiver('string-2',(ResonanceMode(220,.02,1),),(ResonanceRoute('string-1',1),),gain,opened),),stage,'Synthetic test hypothesis',24)


def partitioned(component,notes,frames,pattern):
    state=component.block_state(notes,frames);parts={};cursor=0;index=0
    try:
        while cursor<frames:
            count=min(pattern[index%len(pattern)],frames-cursor)
            result=component.process_block(notes,{},AudioBlock(cursor,count,frames),state)
            for port,values in result.outputs.items():parts.setdefault(port,[]).append(values)
            cursor+=count;index+=1
        return {port:np.concatenate(values) for port,values in parts.items()}
    finally:component.release_block_state(state)


class SympatheticResonanceTests(unittest.TestCase):
    def render(self,p,u,controls=(),block=257):
        engine=SympatheticResonance(ResonanceOptions());state=engine.state(p,controls,len(u));parts=[]
        for start in range(0,len(u),block):parts.append(engine.advance(state,{'string-1':u[start:start+block]},start)['string-2'])
        return np.concatenate(parts),state
    def test_independent_finite_convolution_and_quiescence(self):
        p=profile();u=np.zeros(2000);u[0]=.8;u[900]=.4
        values,state=self.render(p,u)
        mode=p.receivers[0].modes[0];k=np.arange(mode.frames);r=np.exp(-np.log(1000)/(.02*24000))
        expected=np.convolve(u,.2*(1-r)*r**k*np.cos(2*np.pi*220*k/24000))[:len(u)]
        np.testing.assert_allclose(values,expected,atol=2e-16,rtol=1e-12)
        self.assertTrue(np.all(values[1380:]==0));self.assertTrue(np.all(state['receivers']['string-2']['z']==0))
        for size in (1,33,480,1024):np.testing.assert_array_equal(values,self.render(p,u,block=size)[0])
    def test_short_mode_reexcitation_before_long_mode_expires(self):
        p=profile();r=p.receivers[0]
        modes=(ResonanceMode(220,.02,.5),ResonanceMode(440,.08,.5));p=replace(p,receivers=(replace(r,modes=modes),))
        for restart in (480,700):
            u=np.zeros(3000);u[0]=.8;u[restart]=.4
            values,_=self.render(p,u);expected=np.zeros(len(u))
            for m in modes:
                k=np.arange(m.frames);radius=np.exp(-np.log(1000)/(m.t60_seconds*24000))
                expected+=np.convolve(u,.2*m.weight*(1-radius)*radius**k*np.cos(2*np.pi*m.frequency_hz*k/24000))[:len(u)]
            np.testing.assert_allclose(values,expected,atol=2e-16,rtol=2e-12)
            np.testing.assert_array_equal(values,self.render(p,u,block=1)[0])
        engine=SympatheticResonance(ResonanceOptions());state=engine.state(p,(),3000)
        u=np.zeros(600);u[0]=.8;engine.advance(state,{'string-1':u},0)
        self.assertEqual(state['receivers']['string-2']['z'][0],0)
        self.assertNotEqual(state['receivers']['string-2']['z'][1],0)
        with self.assertRaises(ValueError):ResonanceMode(220,0,1)

    def test_resonant_selectivity_mute_reopen(self):
        p=profile();t=np.arange(6000)/24000
        matched,_=self.render(p,.4*np.sin(2*np.pi*220*t));detuned,_=self.render(p,.4*np.sin(2*np.pi*440*t))
        self.assertGreater(np.linalg.norm(matched[3000:]),np.linalg.norm(detuned[3000:])*2)
        u=np.zeros(2400);u[0]=.8
        controls=(ResonanceControl(200,'string-2',False),ResonanceControl(800,'string-2',True))
        wet,_=self.render(p,u,controls)
        self.assertTrue(np.all(wet[224:]==0))
        np.testing.assert_array_equal(wet,self.render(p,u,controls,1)[0])
        with self.assertRaises(ValueError):self.render(p,u,(controls[0],ResonanceControl(210,'string-2',True)))
        with self.assertRaises(ValueError):replace(p.receivers[0],routes=(ResonanceRoute('string-2',1),))
    def test_bounds_and_strict_schema(self):
        p=profile();self.assertEqual(p,ResonanceProfile.parse(p.payload()))
        with self.assertRaises(ValueError):SympatheticResonance(ResonanceOptions(max_history_samples=1)).state(p,(),2000)
        with self.assertRaises(ValueError):SympatheticResonance(ResonanceOptions(max_work=1)).state(p,(),2000)
        with self.assertRaises(ValueError):ResonanceProfile.parse(dict(p.payload(),unknown=1))
        engine=SympatheticResonance(ResonanceOptions());state=engine.state(p,(),2000)
        with self.assertRaises(ValueError):engine.advance(state,{'string-1':np.ones(3)},1)
    def test_candidate_derivation_zero_bypass_and_fret_conflict(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);factory=get_injector(CandidateConfig()).inject(CandidateFactory)
        base=ModelingRequest('g','Guitar',GuitarPhysicsModel(),'Authored test','none','identity',40)
        dry,_=service.run(base);request=base.derive({'resonance':profile().payload()});candidate,_=service.run(request)
        self.assertNotIn('resonance',base.payload());self.assertEqual(candidate,InstrumentCandidate.parse(candidate.to_json()))
        notes=(Note('n',0,1000,40,.4,'string-1'),)
        coupled=factory.create_audio_component(candidate);wet=coupled.process(notes,{},5000).outputs
        self.assertGreater(np.linalg.norm(wet['sympathetic']),0)
        for size in (127,513):
            blocks=np.concatenate([b.outputs['out'] for b in coupled.audio_blocks(notes,{},5000,BlockOptions(size))])
            np.testing.assert_array_equal(wet['out'],blocks)
        zero,_=service.run(base.derive({'resonance':profile(gain=0).payload()}))
        np.testing.assert_array_equal(factory.create_audio_component(zero).process(notes,{},5000).outputs['out'],factory.create_audio_component(dry).process(notes,{},5000).outputs['out'])
        with self.assertRaises(ValueError):coupled.process((Note('fret',0,1000,47,.5,'string-2'),),{},5000)
        with self.assertRaises(ValueError):coupled.process(notes,{},3600)
        with self.assertRaises(ValueError):factory.create_equipment_definition(candidate,'g','G')

    def test_cross_family_stages_and_fresh_playback(self):
        import subprocess,sys,tempfile
        from pathlib import Path
        from submediant.ukulele_profile import load_ukulele_profile
        from submediant.marimba_profile import load_marimba_profile
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        uke=load_ukulele_profile()
        up=ResonanceProfile((ResonanceReceiver('string-1',(ResonanceMode(392,.05,1),),(ResonanceRoute('string-3',1),),.1,True),),'ukulele-endpoint','Test')
        bar=load_marimba_profile().model
        bp=ResonanceProfile((ResonanceReceiver('bar-60',(ResonanceMode(261.6256,.05,1),),(ResonanceRoute('bar-48',1),),.1,True),),'bar-output','Test')
        for model,p,notes,frames in ((uke,up,(Note('u',0,1000,67,.3,'string-3'),),10000),
            (bar,bp,(Note('b',0,1000,48,.3,'bar-48'),),100000)):
            base=ModelingRequest('test','Test',model,'Authored','none','identity',40)
            dry,_=service.run(base);candidate,_=service.run(base.derive({'resonance':p.payload()}))
            component=service.factory.create_audio_component(candidate);whole=component.process(notes,{},frames).outputs
            native=service.factory.create_audio_component(dry).process(notes,{},frames).outputs['out']
            np.testing.assert_allclose(whole['dry'],native,atol=2e-15,rtol=2e-12)
            self.assertGreater(np.linalg.norm(whole['sympathetic']),0)
            for pattern in ((513,),(2047,),(2048,),(2049,),(1,127,2047,3,513,2049,17)):
                blocks=partitioned(component,notes,frames,pattern)
                for port,values in whole.items():
                    with self.subTest(stage=p.stage,port=port,partition=pattern):
                        np.testing.assert_array_equal(values,blocks[port])
            fresh=service.factory.create_audio_component(candidate).process(notes,{},frames).outputs
            for port in whole:np.testing.assert_array_equal(whole[port],fresh[port])
        model=GuitarPhysicsModel();base=ModelingRequest('g','G',model,'Authored','none','identity',40)
        candidate,_=service.run(base.derive({'resonance':profile().payload()}))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'candidate.json';path.write_text(candidate.to_json())
            result=subprocess.check_output([sys.executable,str(Path(__file__).with_name('runtime_instrument_candidate_probe.py')),str(path)],text=True)
            self.assertRegex(result.strip(),r'^[0-9a-f]{64}$')
        class Alternate(SympatheticResonance):implementation_id='alternate-receiver-test'
        class Config(CandidateConfig):
            def get_sympathetic_resonance_class(self):return Alternate
        with self.assertRaises(ValueError):get_injector(Config()).inject(CandidateFactory).create_audio_component(candidate)

    def test_prepared_tiles_are_bounded_owned_and_released(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        candidate,_=service.run(ModelingRequest('g','G',GuitarPhysicsModel(),'Authored','none','identity',40).derive({'resonance':profile().payload()}))
        component=service.factory.create_audio_component(candidate);notes=(Note('n',0,1000,40,.4,'string-1'),)
        state=component.block_state(notes,5000)
        try:
            for invalid in (AudioBlock(1,1,5000),AudioBlock(0,1,5001)):
                with self.assertRaisesRegex(ValueError,'Nonsequential'):component.process_block(notes,{},invalid,state)
            first=component.process_block(notes,{},AudioBlock(0,1,5000),state)
            tile=state['tile']
            self.assertLessEqual(max(len(v) for v in tile.outputs.values()),2048)
            for port,values in first.outputs.items():self.assertFalse(np.shares_memory(values,tile.outputs[port]))
            second=component.process_block(notes,{},AudioBlock(1,1,5000),state)
            self.assertIs(state['tile'],tile)
            self.assertEqual(state['engine']['cursor'],2048)
            with self.assertRaisesRegex(ValueError,'Nonsequential'):component.process_block(notes,{},AudioBlock(0,1,5000),state)
            self.assertEqual(len(second.outputs['out']),1)
        finally:component.release_block_state(state)
        self.assertEqual(state,{})

    def test_receiver_step_limit_preserves_canonical_windows(self):
        from submediant.ukulele_profile import load_ukulele_profile
        class RecordingEngine(SympatheticResonance):
            def __init__(self,options: ResonanceOptions):
                super().__init__(options);self.counts=[]
            def advance(self,state,drives,first):
                self.counts.append(len(next(iter(drives.values()))))
                return super().advance(state,drives,first)
        class Config(PhysicalModelerConfig):
            def get_sympathetic_resonance_class(self):return RecordingEngine
            def get_resonance_options(self):return ResonanceOptions(max_block_frames=127)
        request=ModelingRequest('u','U',load_ukulele_profile(),'Authored','none','identity',40).derive({'resonance':profile(stage='ukulele-endpoint').payload()})
        normal=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        candidate,_=normal.run(request);notes=(Note('n',0,1000,67,.3,'string-1'),)
        expected=normal.factory.create_audio_component(candidate).process(notes,{},10000).outputs
        limited=get_injector(Config()).inject(PhysicalModeler)
        candidate,_=limited.run(request);component=limited.factory.create_audio_component(candidate)
        for pattern in ((17,),(2049,),(1,127,2047,3,513)):
            limited.factory.resonance.counts.clear()
            actual=partitioned(component,notes,10000,pattern)
            for port in expected:
                with self.subTest(port=port,partition=pattern):np.testing.assert_array_equal(expected[port],actual[port])
            counts=limited.factory.resonance.counts
            self.assertEqual(sum(counts),10000)
            self.assertLessEqual(max(counts),127)
            self.assertLess(counts[-1],127)

    def test_modeler_rejects_wrong_stage_and_unsupported_fit(self):
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        request=ModelingRequest('g','G',GuitarPhysicsModel(),'Authored','none','identity',40,resonance=profile(stage='bar-output'))
        with self.assertRaises(ValueError):service.run(request)
        with self.assertRaises(ValueError):replace(request,method='guitar-physics-grid-v1')



if __name__=='__main__':unittest.main()
