"""Acoustic and compatibility checks for the opt-in vertical slice."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch
import numpy as np

from submediant.audio_component import BlockOptions
from submediant.instrument_description import InstrumentDescription
from submediant.xylophone_compiler import XylophoneCompiler, CompiledXylophone, EffectiveBarProfile
from submediant.xylophone_runtime import XylophoneAudio, BarStrike, xylophone_session
from test_instrument_description import description, quantity


def compiled():
    return XylophoneCompiler().compile(InstrumentDescription.parse(json.dumps(description())),
                                      policy='pitch-anchored-prior')


class XylophoneCompilerTests(unittest.TestCase):
    def test_unknown_geometry_requires_explicit_approximation(self):
        spec=InstrumentDescription.parse(json.dumps(description()))
        with self.assertRaisesRegex(ValueError,'geometry'): XylophoneCompiler().compile(spec)
        model=compiled()
        self.assertIsNone(model.bars[0].predicted_hz)
        self.assertTrue(model.limitations)
        self.assertEqual(model,CompiledXylophone.parse(model.to_json()))
        changed=replace(model.profile,gains=(.9,.3,.16,.07))
        self.assertNotEqual(model.identity,XylophoneCompiler().compile(spec,changed,policy=model.policy).identity)
        data=json.loads(model.to_json());data['bars'][0]['modes'][0]['frequency_hz']+=1
        with self.assertRaises(ValueError): CompiledXylophone.parse(json.dumps(data))

    def test_beam_scaling_and_separate_target(self):
        raw=description()
        raw['bars'][0].update(length=quantity(400),width=quantity(40),thickness=quantity(20),
                             density=quantity(800,'kg/m3'),elasticModulus=quantity(12,'GPa'))
        first=XylophoneCompiler().compile(InstrumentDescription.parse(json.dumps(raw)))
        raw['bars'][0]['length']=quantity(800)
        second=XylophoneCompiler().compile(InstrumentDescription.parse(json.dumps(raw)))
        self.assertAlmostEqual(first.bars[0].predicted_hz/second.bars[0].predicted_hz,4)
        self.assertEqual(first.bars[0].target_hz,second.bars[0].target_hz)
        self.assertNotEqual(first.bars[0].predicted_hz,first.bars[0].target_hz)
        self.assertAlmostEqual(first.bars[0].modes[0].frequency_hz,first.bars[0].predicted_hz)
        anchored=XylophoneCompiler().compile(first.spec,policy='pitch-anchored-prior')
        self.assertAlmostEqual(anchored.bars[0].modes[0].frequency_hz,first.bars[0].target_hz)
        self.assertEqual(anchored.bars[0].predicted_hz,first.bars[0].predicted_hz)
        self.assertTrue(any('pitch-anchored' in message for message in anchored.limitations))

    def test_pruned_middle_mode_retains_its_beam_shape(self):
        model=compiled()
        pruned=XylophoneCompiler().compile(model.spec,replace(model.profile,gains=(1,0,.16,.07)),policy=model.policy)
        self.assertEqual(pruned.bars[0].modes[1],model.bars[0].modes[2])
        self.assertEqual(pruned.bars[0].modes[1].beta,model.bars[0].modes[2].beta)

    def test_spectrum_decay_and_block_independence(self):
        model=compiled();events=(BarStrike('hit',0,'bar-C5',.8,.37,'hard'),)
        frames=model.frames_for(events,1)
        batch=XylophoneAudio(model).process(events,{},frames).outputs['out']
        self.assertGreater(np.max(np.abs(batch)),.01)
        for size in (1,17,257,2048):
            actual=np.concatenate([b.outputs['out'] for b in XylophoneAudio(model).audio_blocks(events,{},frames,BlockOptions(size))])
            np.testing.assert_array_equal(batch,actual)
        # Fundamental dominates the generated waveform, rather than a metadata-only assertion.
        spectrum=np.abs(np.fft.rfft(batch,n=65536));freq=np.fft.rfftfreq(65536,1/24000)
        self.assertLess(abs(freq[np.argmax(spectrum)]-model.bars[0].modes[0].frequency_hz),2)
        # A single compiled mode gives an independent exponential-decay oracle.
        one=XylophoneCompiler().compile(model.spec,replace(model.profile,gains=(1,0,0,0)),policy=model.policy)
        wave=XylophoneAudio(one).process(events,{},frames).outputs['out']
        f=one.bars[0].modes[0].frequency_hz
        time=np.arange(2000,6000)/24000
        expected=np.exp(-np.log(1000)*(time-time[0])/one.bars[0].modes[0].t60_seconds)
        # Demodulate analytically at nonzero sine points, away from attack/taper.
        carrier=np.sin(2*np.pi*f*time);mask=np.abs(carrier)>.5
        envelope=wave[2000:6000][mask]/carrier[mask]
        np.testing.assert_allclose(envelope/envelope[0],expected[mask]/expected[mask][0],rtol=1e-10,atol=1e-12)

    def test_dynamics_position_mallet_and_overlapping_rings(self):
        model=compiled();frames=24000;audio=XylophoneAudio(model)
        a=BarStrike('a',0,'bar-C5',.8,.37,'hard')
        base=audio.process((a,),{},frames).outputs['out']
        quiet=audio.process((replace(a,strength=.2),),{},frames).outputs['out']
        self.assertLess(np.linalg.norm(quiet),np.linalg.norm(base)*.4)
        for event in (replace(a,position=.22),replace(a,mallet='soft')):
            self.assertGreater(np.max(np.abs(audio.process((event,),{},frames).outputs['out']-base)),.001)
        b=replace(a,id='b',frame=1200)
        pair=audio.process((a,b),{},frames).outputs['out']
        np.testing.assert_array_equal(pair,base+audio.process((b,),{},frames).outputs['out'])
        self.assertTrue(np.isfinite(pair).all());self.assertLess(np.max(np.abs(pair)),1)

    def test_preflight_rejects_controls_tails_and_excess_polyphony(self):
        model=compiled();event=BarStrike('hit',0,'bar-C5',.8,.37,'hard')
        for events,frames in (((replace(event,target='missing'),),24000),
                              ((replace(event,mallet='missing'),),24000),
                              ((event,event),24000),((event,),100),
                              (tuple(replace(event,id=f'h{i}') for i in range(33)),24000)):
            with self.subTest(events=len(events),frames=frames), self.assertRaises(ValueError):
                XylophoneAudio(model).process(events,{},frames)
        for changes in (dict(strength=True),dict(position=float('nan')),dict(frame=True)):
            with self.subTest(changes=changes),self.assertRaises(ValueError): replace(event,**changes)

    def test_config_injection_is_used(self):
        from submediant.xylophone_runtime import XylophoneConfig, XylophoneVoiceFactory
        class Quiet(XylophoneVoiceFactory):
            implementation_id='test.quiet-xylophone'
            def create(self,model): return super().create(replace(model,level=.01))
        class Config(XylophoneConfig):
            def get_voice_factory_class(self): return Quiet
        normal=xylophone_session(compiled())
        quiet=xylophone_session(compiled(),Config)
        event=(BarStrike('hit',0,'bar-C5',.8,.37,'hard'),)
        self.assertNotEqual(normal.identity,quiet.identity)
        self.assertLess(np.linalg.norm(quiet.render(event,1)),np.linalg.norm(normal.render(event,1)))

    def test_block_scratch_is_bounded_on_a_long_clock(self):
        model=compiled();events=(BarStrike('hit',13,'bar-C5',.8,.37,'hard'),)
        arange=np.arange
        sizes=[]
        def bounded(*args,**kwargs):
            result=arange(*args,**kwargs);sizes.append(len(result))
            self.assertLessEqual(len(result),127)
            return result
        with patch('submediant.xylophone_runtime.np.arange',side_effect=bounded):
            iterator=XylophoneAudio(model).audio_blocks(events,{},90*24000,BlockOptions(127))
            try:
                for _ in range(5): next(iterator)
            finally: iterator.close()
        self.assertTrue(sizes)


if __name__=='__main__': unittest.main()
