from percussion_render_support import kit_factory
"""Waveform contracts characterized before introducing scoped history buffers."""
from dataclasses import replace
import unittest
import platform
import numpy as np
from submediant.component_model import ComponentDefinition
from submediant.equipment_model import RoomDefinition,Reflection,audio_in,audio_out,wire
from submediant.equipment_dsp import AcousticRoom,CompositeAudioComponent,SumAudio
from submediant.signal_spool import SignalStoreBuilder,SpoolOptions


def shifted(values,delay,gain):
    result=np.zeros(len(values))
    if delay<len(values): result[delay:]=values[:-delay]*gain
    return result


class AudioHistoryEdgeTests(unittest.TestCase):
    def render_component(self,component,values):
        from audio_block_support import render_blocks
        expected=component.process((),{'in':values},len(values)).outputs['out']
        definition=component.component if hasattr(component,'component') else component.definition.component
        for size in (1,7,17,32):
            actual,_=render_blocks(component,definition,(),{'in':values},len(values),size)
            np.testing.assert_array_equal(actual['out'],expected)
        return expected

    def test_delay_boundaries_initial_silence_and_final_partial_window(self):
        for frames in (1,7,8,17,33,129,257):
            for delay in (1,7,17,31):
                with self.subTest(frames=frames,delay=delay):
                    source=np.zeros(frames)
                    for i in (0,6,7,8,15,16,17,frames-1):
                        if i<frames: source[i]=(i+1)/512
                    before=source.copy()
                    room=AcousticRoom(RoomDefinition('room','Room',reflections=(Reflection(delay,.5),)))
                    np.testing.assert_array_equal(self.render_component(room,source),shifted(source,delay,.5))
                    np.testing.assert_array_equal(source,before)

    def test_nested_fanout_serial_delay_and_dry_branch(self):
        a=RoomDefinition('a','First',reflections=(Reflection(7,.5),))
        b=RoomDefinition('b','Second',reflections=(Reflection(17,.25),))
        inner=ComponentDefinition('inner','Nested',(audio_in(),audio_out()),(b.component,),
            (wire(None,'in','b','in'),wire('b','out',None,'out')))
        summer=ComponentDefinition('sum','Sum',(audio_in(),audio_out()))
        graph=ComponentDefinition('root','Root',(audio_in(),audio_out()),(a.component,inner,summer),
            (wire(None,'in','a','in'),wire('a','out','inner','in'),wire(None,'in','sum','in'),
             wire('a','out','sum','in'),wire('inner','out','sum','in'),wire('sum','out',None,'out')))
        for frames in (33,129,257):
            with self.subTest(frames=frames):
                source=np.arange(frames,dtype=float)/4096
                component=CompositeAudioComponent(graph,{'a':AcousticRoom(a),
                    'inner':CompositeAudioComponent(inner,{'b':AcousticRoom(b)}),'sum':SumAudio()})
                np.testing.assert_array_equal(self.render_component(component,source),source+shifted(source,7,.5)+shifted(source,24,.125))
                np.testing.assert_array_equal(self.render_component(component,source),source+shifted(source,7,.5)+shifted(source,24,.125))

    def test_discarded_route_does_not_destroy_other_captures(self):
        for cache,chunk in ((7,7),(11,3),(3,7)):
            with self.subTest(cache=cache,chunk=chunk):
                with SignalStoreBuilder(SpoolOptions(cache_samples=cache,chunk_samples=chunk,read_samples=2)) as writer:
                    source=np.arange(33,dtype=float)
                    writer.add('original',source);writer.add('route',source*.5);writer.add('survivor',source*.25)
                    writer.discard('route')
                    np.testing.assert_array_equal(writer['original'][:],source)
                    np.testing.assert_array_equal(writer['survivor'][:],source*.25)
                    with writer.finish() as store:
                        self.assertEqual(set(store),{'original','survivor'})
                        np.testing.assert_array_equal(store['survivor'][-1:],[8.])

    def test_frozen_pre_refactor_signal_and_wav_hashes(self):
        from hashlib import sha256
        import json
        from pathlib import Path
        from test_equipment_performance import fixture
        from submediant.equipment_studio import EquipmentStudio
        expected=json.loads((Path(__file__).parent/'fixtures/audio-history-baseline.json').read_text())
        for room,record in expected.items():
            with self.subTest(room=room):
                song,studio,binding=fixture(room)
                result=EquipmentStudio(studio).session(song,binding).render()
                self.assertEqual(result.wav_sha256,record['wavSha256'])
                self.assertEqual(result.frames,record['frames'])
                arrays={'/'.join((*ref.path,ref.port)):v for ref,v in result.signals.items()}
                assert_frozen_signals(self,arrays,record)

    def test_percussion_strikes_chokes_and_hat_state_at_boundaries(self):
        from hashlib import sha256
        import json
        from pathlib import Path
        result=percussion_boundary_audio()
        expected=json.loads((Path(__file__).parent/'fixtures/percussion-history-baseline.json').read_text())
        arrays={**{f'output/{p}':v for p,v in result.outputs.items()},
                **{'/'.join((*ref.path,ref.port)):v for ref,v in result.internal.items()}}
        assert_frozen_signals(self,arrays,expected)


def percussion_boundary_audio():
    from submediant.percussion_legacy import RockDrumKitDefinition
    from submediant.percussion_events import DrumStrike,CymbalStrike,HatPosition,HatState,Choke
    from submediant.percussion_factory import PercussionKitFactory
    from submediant.equipment_binding_resolution import resolve_equipment
    from submediant.parameter_bindings import ParameterResolver
    definition=resolve_equipment(RockDrumKitDefinition('kit','Kit'),ParameterResolver())
    events=(DrumStrike('kick',0,'kick',.7),HatPosition('open',0,'hi-hat',HatState.OPEN),
        CymbalStrike('hat-a',0,'hi-hat',.6),HatPosition('close',127,'hi-hat',HatState.CLOSED),
        CymbalStrike('hat-b',127,'hi-hat',.5),DrumStrike('snare',128,'snare',.6),
        HatPosition('reopen',256,'hi-hat',HatState.OPEN),CymbalStrike('hat-c',257,'hi-hat',.6),
        CymbalStrike('crash',511,'crash',.5),Choke('stop',513,'hi-hat'))
    from audio_block_support import render_blocks
    component=kit_factory().create(definition)
    result=component.process(events,{},1025)
    for size in (1,7,127,128,257):
        actual,signals=render_blocks(component,definition.component,events,{},1025,size)
        for port,waveform in result.outputs.items(): np.testing.assert_allclose(actual[port],waveform,atol=1e-14,rtol=0)
        for ref,waveform in result.internal.items(): np.testing.assert_allclose(signals[ref],waveform,atol=1e-14,rtol=0)
    return result


def assert_frozen_signals(test,arrays,record):
    from hashlib import sha256
    test.assertEqual(set(arrays),set(record['signals']))
    # Raw float-byte pins are scoped to their original NumPy/CPU environment;
    # portable PCM pins and numeric boundary probes remain unconditional.
    scope=dict(numpy=np.__version__,system=platform.system(),machine=platform.machine())
    if scope==record['environment']:
        test.assertEqual({key:sha256(v.tobytes()).hexdigest() for key,v in arrays.items()},record['signals'])
    for key,probes in record['probes'].items():
        np.testing.assert_allclose([arrays[key][i] for i,_ in probes],[v for _,v in probes],atol=2e-12,rtol=0,err_msg=key)
