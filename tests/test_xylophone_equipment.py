"""Native xylophone binding, routing, observations and bounded playback."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
import numpy as np

from submediant import EquipmentStudio,EquipmentStudioConfig,EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,MusicalPart,Note,PerformanceBinding,PartAssignment
from submediant.component_model import InstrumentFamily,SignalRef
from submediant.xylophone_equipment import XylophoneDefinition,MalletInstrumentDefinition
from submediant.audio_component import BlockOptions
from submediant.xylophone_dsp import XylophoneFactory,XylophoneKernelProvider,XylophonePreparationOptions,XylophoneBarBank
from submediant.studio_instruments import RecipeRenderer
from submediant.phrase_directions import PerformanceMode,PhraseDirection,DirectionProfile
from unittest.mock import patch


def fixture():
    definition=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,
        id='xylophone-test',devices=[dict(id='xylo',label='Xylophone',kind='xylophone',level=1),
        dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['xylo','out'],target=['mix','in'],gain=1)],master=['mix','out']))
    notes=(Note('first',0,240,65,.7,'bar-65'),Note('repeat',600,240,65,.5,'bar-65'),
           Note('second',600,240,72,.8,'bar-72'))
    song=MusicalSong('Native xylophone',2400,(MusicalPart('mallets',InstrumentFamily.PERCUSSION,notes),))
    return song,definition,PerformanceBinding((PartAssignment('mallets','xylo'),))


class XylophoneEquipmentTests(unittest.TestCase):
    def test_hierarchy_bindings_and_actual_bar_outputs(self):
        song,definition,binding=fixture()
        self.assertIsInstance(definition.devices[0],MalletInstrumentDefinition)
        with self.assertRaises(TypeError): MalletInstrumentDefinition('abstract','Abstract')
        result=EquipmentStudio(definition).session(song,binding).render()
        bars=[result.signals[SignalRef(('xylo','bars'),f'bar-{p}')] for p in range(65,84)]
        np.testing.assert_array_equal(sum(bars),result.signals[SignalRef(('xylo',),'out')])
        self.assertGreater(np.max(np.abs(bars[0][840:4000])),0)
        self.assertTrue(all(np.max(np.abs(bars[i]))==0 for i in range(19) if i not in (0,7)))
        self.assertGreater(result.frames,song.duration_frames)
        self.assertEqual(result.wav,EquipmentStudio(definition).session(song,binding).render().wav)

    def test_spooled_partitions_preserve_pcm_and_observations(self):
        song,definition,binding=fixture()
        expected=EquipmentStudio(definition).session(song,binding).render()
        for size in (17,257,2048):
            class Custom(EquipmentStudioConfig):
                def get_block_options(self):return BlockOptions(size)
                def get_spool_options(self):
                    from submediant.signal_spool import SpoolOptions
                    return SpoolOptions(cache_samples=4096,chunk_samples=1024,read_samples=257)
            with tempfile.TemporaryDirectory() as directory:
                with EquipmentStudio(definition,Custom).session(song,binding).export(Path(directory)/'out.wav') as result:
                    self.assertEqual(result.wav,expected.wav)
                    for ref,values in expected.signals.items():
                        np.testing.assert_array_equal(result.signals[ref][:],values)

    def test_pitch_voice_and_technique_validation(self):
        song,definition,binding=fixture()
        for note in (replace(song.parts[0].notes[0],pitch=84,voice='bar-84'),
                     replace(song.parts[0].notes[0],voice='string-1')):
            invalid=replace(song,parts=(replace(song.parts[0],notes=(note,)),))
            with self.assertRaises(ValueError):EquipmentStudio(definition).session(invalid,binding)

    def test_navy_and_interface_projection_preserve_audio_and_observations(self):
        from submediant.skin_model import NAVY,GUITAR,resolve_skin
        song,definition,binding=fixture()
        self.assertEqual(resolve_skin('navy'),NAVY)
        self.assertEqual(definition.devices[0].resolved_skin(GUITAR),NAVY)
        expected=EquipmentStudio(definition).session(song,binding).render()
        projected=replace(definition,devices=(replace(definition.devices[0],show_components=False,skin=GUITAR),*definition.devices[1:]))
        actual=EquipmentStudio(projected).session(song,binding).render()
        self.assertEqual(actual.wav,expected.wav)
        self.assertEqual(set(actual.signals),set(expected.signals))
        for ref,values in expected.signals.items():np.testing.assert_array_equal(actual.signals[ref],values)

    def test_serialized_visibility_and_profile_identity(self):
        import json
        from submediant.equipment_model import decode_device
        from submediant.component_model import identity
        source=dict(id='x',label='Xylophone',kind='xylophone',showComponents=False,skin='navy')
        device=decode_device(json.loads(json.dumps(source)))
        self.assertFalse(device.show_components)
        self.assertTrue(decode_device(dict(id='x',label='Xylophone',kind='xylophone')).show_components)
        for value in (0,1,'false',None):
            with self.assertRaises(ValueError):decode_device(dict(source,showComponents=value))
        changed=replace(device.profile,source_freeze_sha256='0'*64)
        self.assertNotEqual(identity(device),identity(replace(device,profile=changed)))
        hit=replace(device.profile.hits[0],wav_sha256='0'*64)
        changed=replace(device.profile,hits=(hit,*device.profile.hits[1:]))
        self.assertNotEqual(identity(device),identity(replace(device,profile=changed)))

    def test_all_packaged_responses_match_native_unit_strikes(self):
        from submediant.wiggle_vm import render_recipe
        from hashlib import sha256
        provider=XylophoneKernelProvider(RecipeRenderer(),XylophonePreparationOptions())
        for mallet in ('hardrubber','rosewood'):
            definition=XylophoneDefinition('x','Xylophone',level=1,mallet=mallet)
            for pitch in definition.pitches:
                with self.subTest(pitch=pitch,mallet=mallet):
                    hit=definition.profile.hit(pitch,mallet)
                    note=Note('hit',0,1,pitch,1,f'bar-{pitch}')
                    result=XylophoneBarBank(definition,provider).process((note,),{},hit.frames)
                    np.testing.assert_array_equal(np.rint(result.outputs['out']*32767).astype(np.int32),render_recipe(hit.recipe))

    def test_native_modes_interpret_once_and_preserve_authored_content(self):
        song,definition,binding=fixture()
        song=replace(song,tempo_bpm=120)
        baseline=EquipmentStudio(definition).session(song,binding).render()
        hashes={}
        for mode in PerformanceMode:
            session=EquipmentStudio(definition).session(song,binding,performance_mode=mode)
            notes=session.plan.devices[0].notes
            for actual,authored in zip(notes,song.parts[0].notes):
                self.assertEqual((actual.pitch,actual.start_frame,actual.duration_frames,actual.voice),
                                 (authored.pitch,authored.start_frame,authored.duration_frames,authored.voice))
            hashes[mode]=session.render().wav_sha256
        self.assertEqual(hashes[PerformanceMode.NORMAL],baseline.wav_sha256)
        self.assertEqual(hashes[PerformanceMode.NORMAL],hashes[PerformanceMode.NON_EXPRESSIVE])
        self.assertEqual(len(set(hashes.values())),3)
        phrase=PhraseDirection('p',DirectionProfile.AWKWARD,0,.2,('mallets',),1,0)
        tagged=replace(song,phrases=(phrase,))
        suppressed=EquipmentStudio(definition).session(tagged,binding,performance_mode=PerformanceMode.NON_EXPRESSIVE).render()
        self.assertEqual(suppressed.wav,baseline.wav)

    def test_provider_factory_identity_and_no_cross_session_cache(self):
        calls=[]
        class Recording(RecipeRenderer):
            def render(self,*args,**kwargs):
                calls.append(1);return super().render(*args,**kwargs)
        class DifferentFactory(XylophoneFactory):implementation_id='test.native-xylo'
        class Custom(EquipmentStudioConfig):
            def get_xylophone_recipe_renderer_class(self):return Recording
            def get_xylophone_factory_class(self):return DifferentFactory
        song,definition,binding=fixture()
        expected=EquipmentStudio(definition).session(song,binding).render()
        session=EquipmentStudio(definition,Custom).session(song,binding)
        for _ in range(2):
            actual=session.render()
            self.assertEqual(actual.wav,expected.wav);self.assertNotEqual(actual.render_id,expected.render_id)
        self.assertEqual(len(calls),4) # two pitches, prepared afresh for each render

    def test_preparation_budget_and_pin_rejection(self):
        song,definition,binding=fixture()
        class Small(EquipmentStudioConfig):
            def get_xylophone_preparation_options(self):return XylophonePreparationOptions(max_samples=1)
        with patch.object(RecipeRenderer,'render',side_effect=AssertionError('DSP ran')):
            with self.assertRaisesRegex(ValueError,'budget'):
                EquipmentStudio(definition,Small).session(song,binding).render()
        class Changed(RecipeRenderer):
            def render(self,*args,**kwargs):
                values=super().render(*args,**kwargs);values[1]+=1;return values
        class Bad(EquipmentStudioConfig):
            def get_xylophone_recipe_renderer_class(self):return Changed
        with self.assertRaisesRegex(ValueError,'pin mismatch'):
            EquipmentStudio(definition,Bad).session(song,binding).render()

    def test_note_off_ring_boundaries_and_cleanup(self):
        definition=XylophoneDefinition('x','Xylophone',level=1)
        provider=XylophoneKernelProvider(RecipeRenderer(),XylophonePreparationOptions())
        bank=XylophoneBarBank(definition,provider);hit=definition.profile.hit(65,definition.mallet)
        note=Note('first',0,1,65,.5,'bar-65')
        with self.assertRaisesRegex(ValueError,'truncate'):bank.block_state((note,),hit.frames-1)
        a=bank.process((note,),{},hit.frames).outputs['out']
        b=bank.process((replace(note,duration_frames=1000),),{},hit.frames).outputs['out']
        np.testing.assert_array_equal(a,b)
        state=bank.block_state((note,),hit.frames);self.assertTrue(state['kernels'])
        bank.release_block_state(state);self.assertEqual(state,{})
        stream=bank.audio_blocks((note,),{},hit.frames,BlockOptions(17));next(stream);stream.close()
        np.testing.assert_array_equal(a,bank.process((note,),{},hit.frames).outputs['out'])
        triple=tuple(Note(str(p),0,1,p,.1,f'bar-{p}') for p in (65,66,67))
        with self.assertRaisesRegex(ValueError,'two simultaneous'):definition.validate_events(triple)
        dense=tuple(Note(f'n{i}',i,1,65,.1,'bar-65') for i in range(33))
        with self.assertRaisesRegex(ValueError,'32 natural'):definition.validate_events(dense)

    def test_failed_preparation_does_not_poison_fresh_render(self):
        class Interrupted(RecipeRenderer):
            def __init__(self):self.calls=0
            def render(self,*args,**kwargs):
                self.calls+=1
                if self.calls==2:raise RuntimeError('cancel preparation')
                return super().render(*args,**kwargs)
        song,definition,binding=fixture()
        provider=XylophoneKernelProvider(Interrupted(),XylophonePreparationOptions())
        bank=XylophoneBarBank(definition.devices[0],provider)
        with self.assertRaisesRegex(RuntimeError,'cancel preparation'):
            bank.block_state(song.parts[0].notes,40000)
        state=bank.block_state(song.parts[0].notes,40000)
        self.assertEqual(set(state['kernels']),{65,72});bank.release_block_state(state)


if __name__=='__main__':unittest.main()
