"""History bounds, expired leases, persistent state and block-local allocation."""
from dataclasses import replace
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import numpy as np
from submediant.audio_component import AudioBlock,SampleHistory,AudioComponent,BlockOptions,DeviceAudio
from submediant.component_model import ComponentDefinition
from submediant.equipment_model import RoomDefinition,Reflection,GuitarDefinition,audio_in,audio_out
from submediant.equipment_dsp import AcousticRoom,StringGenerators
from submediant.signal_spool import SignalStoreBuilder,SpoolOptions
from audio_block_support import render_blocks


class AudioComponentTests(unittest.TestCase):
    def test_history_bounds_padding_expiry_and_independent_consumers(self):
        source=np.arange(5,dtype=float)
        a=SampleHistory(source,3);b=SampleHistory(source,1)
        try:
            first=a.open_block(AudioBlock(0,3,7))
            np.testing.assert_array_equal(first.read(-3,3),[0,0,0,0,1,2])
            with self.assertRaisesRegex(ValueError,'lookback'): first.read(-4,1)
            with self.assertRaisesRegex(ValueError,'current block'): first.read(0,4)
            second=a.open_block(AudioBlock(3,4,7))
            with self.assertRaisesRegex(ValueError,'Expired'): first.current()
            np.testing.assert_array_equal(second.read(0,7),[0,1,2,3,4,0,0])
            sibling=b.open_block(AudioBlock(0,3,7));a.close()
            np.testing.assert_array_equal(sibling.current(),[0,1,2])
            with self.assertRaisesRegex(ValueError,'Expired'): second.current()
            with self.assertRaisesRegex(ValueError,'closed'): a.open_block(AudioBlock(7,1,8))
            with self.assertRaisesRegex(ValueError,'Nonsequential'): b.open_block(AudioBlock(4,1,7))
            with self.assertRaises(ValueError): sibling.current().setflags(write=True)
        finally: a.close();b.close()

    def test_custom_process_override_requires_explicit_block_implementation(self):
        class Wrong(AcousticRoom):
            def process(self,notes,inputs,frames): return super().process(notes,inputs,frames)
        with self.assertRaisesRegex(ValueError,'explicit block'): Wrong(RoomDefinition('r','Room')).validate_blocks()
        class Explicit(Wrong):
            process_block=AcousticRoom.process_block
        # A new block override explicitly accepts the inherited custom process.
        Explicit(RoomDefinition('r','Room')).validate_blocks()

    def test_disk_page_eviction_does_not_widen_history_access(self):
        with SignalStoreBuilder(SpoolOptions(cache_samples=7,chunk_samples=7,read_samples=2)) as writer:
            writer.add('a',np.arange(40,dtype=float));writer.add('pressure',np.zeros(20));store=writer.finish()
        with store:
            lease=SampleHistory(store['a'],7)
            try:
                for start in range(0,40,5):
                    window=lease.open_block(AudioBlock(start,5,40))
                    first=max(0,start-7)
                    np.testing.assert_array_equal(window.read(first,start+5),np.arange(first,start+5))
                    with self.assertRaisesRegex(ValueError,'lookback'): window.read(start-8,start)
            finally: lease.close()

    def test_output_staging_failure_cleans_disk_and_reserved_memory(self):
        with tempfile.TemporaryDirectory() as folder:
            options=SpoolOptions(cache_samples=13,chunk_samples=5,directory=Path(folder))
            with self.assertRaisesRegex(OSError,'disk full'):
                with SignalStoreBuilder(options) as writer:
                    with patch('submediant.signal_spool._write_extent',side_effect=OSError('disk full')):
                        writer.add_blocks(('a','b'),({'a':np.ones(3),'b':np.zeros(3)} for _ in range(20)),60)
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_long_note_allocates_only_current_span_and_state_is_fresh(self):
        from submediant.performance_model import Note
        component=StringGenerators(GuitarDefinition('g','Guitar'))
        note=Note('sustain',0,240000,60,.6,'string-4')
        arrays=[];zeros=np.zeros
        def bounded(shape,*args,**kwargs):
            if isinstance(shape,int): self.assertLessEqual(shape,257)
            return zeros(shape,*args,**kwargs)
        with patch('submediant.equipment_blocks.np.zeros',side_effect=bounded):
            first=[block.outputs['out'].copy() for block in component.audio_blocks((note,),{},240000,BlockOptions(257))]
        second=[block.outputs['out'] for block in component.audio_blocks((note,),{},240000,BlockOptions(257))]
        np.testing.assert_array_equal(np.concatenate(first),np.concatenate(second))
        np.testing.assert_array_equal(np.concatenate(first),component.process((note,),{},240000).outputs['out'])

    def test_block_size_changes_do_not_change_delay_timing_or_tails(self):
        d=RoomDefinition('r','Room',reflections=(Reflection(7,.5),Reflection(31,.25)))
        source=np.zeros(129);source[[0,6,7,8,127]]=1
        expected=AcousticRoom(d).process((),{'in':source},129).outputs['out']
        for size in (1,7,16,31,128):
            with self.subTest(size=size):
                result,_=render_blocks(AcousticRoom(d),d.component,(),{'in':source},129,size)
                np.testing.assert_array_equal(result['out'],expected)

    def test_released_disk_buffer_is_not_silently_zero_padded(self):
        with SignalStoreBuilder(SpoolOptions(cache_samples=11,chunk_samples=7)) as writer:
            source=writer.add('route',np.arange(9,dtype=float));lease=SampleHistory(source,3)
            window=lease.open_block(AudioBlock(0,5,9));writer.discard('route')
            with self.assertRaisesRegex(ValueError,'released'): window.current()
            lease.close()

    def test_cancellation_closes_windows_and_fresh_run_resets_state(self):
        windows=[]
        class Recorder(AudioComponent):
            def process(self,notes,inputs,frames): raise NotImplementedError
            def process_block(self,notes,inputs,block,state):
                windows.append(inputs['in']);state['calls']=state.get('calls',0)+1
                return DeviceAudio({'out':inputs['in'].current()*state['calls']},{})
        recorder=Recorder();stream=recorder.audio_blocks((),{'in':np.ones(9)},9,BlockOptions(4))
        next(stream);next(stream);stream.close()
        with self.assertRaisesRegex(ValueError,'Expired'): windows[-1].current()
        fresh=list(recorder.audio_blocks((),{'in':np.ones(9)},9,BlockOptions(4)))
        np.testing.assert_array_equal(np.concatenate([r.outputs['out'] for r in fresh]),[1,1,1,1,2,2,2,2,3])

    def test_unequal_input_endings_pad_only_known_end_of_signal(self):
        definition=RoomDefinition('r','Room',reflections=(Reflection(7,.5),))
        source=np.arange(5,dtype=float)
        actual,_=render_blocks(AcousticRoom(definition),definition.component,(),{'in':source},33,7)
        expected=np.zeros(33);expected[7:12]=source*.5
        np.testing.assert_array_equal(actual['out'],expected)

    def test_malformed_late_component_rejected_before_source_executes(self):
        from test_equipment_performance import fixture
        from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
        from submediant.equipment_dsp import Mixer,MixerFactory
        class Unsupported(Mixer):
            def process(self,*args): return super().process(*args)
        class Factory(MixerFactory):
            implementation_id='test.unsupported-block'
            def create(self,d): return Unsupported(d)
        class Config(EquipmentStudioConfig):
            def get_mixer_factory_class(self): return Factory
        song,studio,binding=fixture()
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(StringGenerators,'process_block',side_effect=AssertionError('DSP started')) as source:
                with self.assertRaisesRegex(ValueError,'explicit block'):
                    EquipmentStudio(studio,Config).session(song,binding).export(Path(folder)/'out.wav')
                source.assert_not_called()
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_invalid_clocks_and_short_block_outputs_reject(self):
        for start,frames,total in ((0,0,5),(True,1,5),(4,2,5),(-1,1,5)):
            with self.subTest(start=start,frames=frames,total=total),self.assertRaises(ValueError): AudioBlock(start,frames,total)
        class Short(AudioComponent):
            def process(self,*args): raise NotImplementedError
            def process_block(self,notes,inputs,block,state): return DeviceAudio({'out':np.zeros(1)},{})
        with self.assertRaisesRegex(ValueError,'block waveform'):
            list(Short().audio_blocks((),{},5,BlockOptions(4)))

    def test_long_history_reads_are_tiled_instead_of_materialized(self):
        lease=SampleHistory(np.arange(9,dtype=float),7,max_read_frames=4)
        try:
            window=lease.open_block(AudioBlock(0,3,9))
            with self.assertRaisesRegex(ValueError,'bounded window'): window.read(-7,3)
            chunks=list(window.iter_chunks(-7,3))
            self.assertTrue(all(len(c)<=4 for c in chunks))
            np.testing.assert_array_equal(np.concatenate(chunks),[0]*8+[1,2])
        finally: lease.close()

    def test_three_output_component_preserves_every_port(self):
        class Three(AudioComponent):
            def process(self,notes,inputs,frames):
                return DeviceAudio({p:np.arange(frames,dtype=float)*gain for p,gain in (('a',1),('b',2),('c',-1))},{})
            def process_block(self,notes,inputs,block,state):
                return DeviceAudio({p:np.arange(block.start,block.end,dtype=float)*gain for p,gain in (('a',1),('b',2),('c',-1))},{})
        definition=ComponentDefinition('three','Three',tuple(audio_out(p) for p in ('a','b','c')))
        actual,_=render_blocks(Three(),definition,(),{},33,7)
        for port,gain in (('a',1),('b',2),('c',-1)): np.testing.assert_array_equal(actual[port],np.arange(33)*gain)

    def test_partial_fft_partitions_preserve_causality_and_finite_support(self):
        from submediant.equipment_dsp import ModalResonator
        from submediant.equipment_model import CabinetMode
        mode=CabinetMode('mode',330,.05,.5);source=np.zeros(2401);source[[0,127,128,1023,1200]]=1
        component=ModalResonator(mode)
        definition=ComponentDefinition('mode','Mode',(audio_in(),audio_out()))
        reference=component.process((),{'in':source},len(source)).outputs['out']
        for size in (127,513,1025):
            with self.subTest(size=size):
                actual,_=render_blocks(component,definition,(),{'in':source},len(source),size)
                np.testing.assert_allclose(actual['out'],reference,atol=1e-14,rtol=0)
                self.assertEqual(actual['out'][-1],0)
