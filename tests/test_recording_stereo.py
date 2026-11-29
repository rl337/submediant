"""Public recording sessions: acoustic coverage, stereo PCM, diagrams and isolation."""
from dataclasses import replace
import io
from pathlib import Path
import tempfile
import unittest
import wave
from unittest.mock import patch
import numpy as np
from submediant import (EquipmentStudio, EquipmentStudioConfig, RecordingStudioDefinition,
    AcousticEmitter, MicrophoneDefinition, MicrophoneArrival, MicrophonePattern,
    StereoMixerDefinition, StereoMixerChannel, MusicalSong, MusicalPart, Note,
    PerformanceBinding, PartAssignment)
from submediant.component_model import InstrumentFamily, SignalRef, PortKind, RATE, DisplayElement, DisplayKind
from submediant.equipment_model import SixStringSimpleElectricDefinition, Endpoint, Connection, EquipmentLayoutStyle
from submediant.audio_component import BlockOptions
from submediant.signal_spool import SpoolOptions
from submediant.microphone_dsp import MicrophoneFactory
from submediant.stereo_console_dsp import StereoMixerFactory
from submediant.recording_model import acoustic_label


def recording_definition():
    sources=tuple(SixStringSimpleElectricDefinition(n,n,show_components=False) for n in ('a','b'))
    microphones=tuple(MicrophoneDefinition('mic-'+n,'Mic '+n,pattern=MicrophonePattern.OMNI,filter_frames=64 if n=='a' else 256,
        arrivals=tuple(MicrophoneArrival(s,Endpoint(s,'out'),distance,angle) for s,distance,angle in
                       (('a',.5 if n=='a' else 2,0),('b',2 if n=='a' else .5,90)))) for n in ('a','b'))
    console=StereoMixerDefinition('mix','Stereo console',gain=.5,channels=(
        StereoMixerChannel('a','Mic A',left=1,right=0),StereoMixerChannel('b','Mic B',left=0,right=1)))
    return RecordingStudioDefinition('recording',(*sources,*microphones,console),
        tuple(Connection(Endpoint('mic-'+n,'out'),Endpoint('mix',n)) for n in ('a','b')),
        Endpoint('mix','left'),layout_style=EquipmentLayoutStyle.TABLETOP,
        emitters=tuple(AcousticEmitter(Endpoint(n,'out')) for n in ('a','b')),master_right=Endpoint('mix','right'))


def recording_session(definition=None,config=EquipmentStudioConfig):
    song=MusicalSong('Recording test',2600,tuple(MusicalPart(n,InstrumentFamily.STRING,
        (Note('note',i*401,700,64+i*5,.4,'string-1'),)) for i,n in enumerate(('a','b'))))
    return EquipmentStudio(definition or recording_definition(),config).session(song,
        PerformanceBinding(tuple(PartAssignment(n,n) for n in ('a','b'))))


class RecordingStereoTests(unittest.TestCase):
    def test_effective_master_mapping_participates_in_render_identity(self):
        session=recording_session();base=session.render()
        studio=session.plan.effective_studio
        swapped=replace(studio,master=studio.master_right,master_right=studio.master)
        plan=replace(session.plan,effective_studio=swapped)
        actual=session.renderer.render(session.song,session.studio,session.binding,plan)
        np.testing.assert_array_equal(actual.pcm,base.pcm[:,::-1])
        self.assertNotEqual(actual.render_id,base.render_id)

    def test_master_left_and_right_levels_are_independent(self):
        d=recording_definition()
        muted=replace(d,devices=tuple(replace(v,left=0,right=.5) if v.id=='mix' else v for v in d.devices))
        base=recording_session(d).render();actual=recording_session(muted).render()
        self.assertFalse(np.any(actual.pcm[:,0]))
        np.testing.assert_array_equal(actual.signals[SignalRef(('mix',),'right')],base.signals[SignalRef(('mix',),'right')]*.5)
        for ref in base.signals:
            if ref.path[0]!='mix':np.testing.assert_array_equal(actual.signals[ref],base.signals[ref])

    def test_stereo_pcm_and_real_channel_observations(self):
        result=recording_session().render()
        self.assertEqual(result.pcm.shape,(result.frames,2));self.assertFalse(result.pcm.flags.writeable)
        self.assertTrue(np.any(result.pcm[:,0]!=result.pcm[:,1]))
        for channel,other in (('a','right'),('b','left')):
            self.assertFalse(np.any(result.signals[SignalRef(('mix',channel),other)]))
        with wave.open(io.BytesIO(result.wav),'rb') as wav:
            self.assertEqual((wav.getnchannels(),wav.getframerate(),wav.getnframes()),(2,RATE,result.frames))
            pcm=np.frombuffer(wav.readframes(result.frames),dtype='<i2').reshape(-1,2)
        np.testing.assert_array_equal(result.pcm,pcm)
        for i,side in enumerate(('left','right')):
            np.testing.assert_array_equal(pcm[:,i],np.rint(result.signals[SignalRef(('mix',),side)]*32767).astype('<i2'))
        self.assertEqual(recording_session().render().wav,result.wav)

    def test_awkward_block_sizes_match_batch_pcm_and_signals(self):
        expected=recording_session().render()
        with tempfile.TemporaryDirectory() as directory:
            for size in (31,127,2048):
                class Config(EquipmentStudioConfig):
                    def get_block_options(self):return BlockOptions(size)
                    def get_spool_options(self):return SpoolOptions(cache_samples=4096,chunk_samples=257,read_samples=127,max_chunks=8192)
                with self.subTest(size=size),recording_session(config=Config).export(Path(directory)/'master.wav') as actual:
                    self.assertEqual(actual.wav,expected.wav)
                    self.assertEqual(len(actual.pcm),expected.frames)
                    self.assertEqual(actual.pcm.tobytes(),expected.pcm.tobytes())
                    self.assertLessEqual(actual.signals.resident_samples,4096)
                    for ref in expected.signals:
                        np.testing.assert_allclose(actual.signals[ref][:],expected.signals[ref],atol=2e-12,rtol=0,err_msg=str(ref))

    def test_arrival_coverage_room_isolation_and_invalid_graphs(self):
        d=recording_definition();mic=next(v for v in d.devices if v.id=='mic-a')
        def changing(m):return replace(d,devices=tuple(m if v.id==mic.id else v for v in d.devices))
        invalid=(replace(mic,arrivals=mic.arrivals[:1]),replace(mic,room='other'),
                 replace(mic,arrivals=(replace(mic.arrivals[0],source=Endpoint('mix','left')),mic.arrivals[1])))
        for m in invalid:
            with self.subTest(m=m),self.assertRaises(ValueError):changing(m)
        isolated=replace(d,emitters=(AcousticEmitter(Endpoint('a','out'),'a-room'),AcousticEmitter(Endpoint('b','out'),'b-room')),
            devices=tuple(replace(v,room=v.id[-1]+'-room',arrivals=tuple(a for a in v.arrivals if a.source.device==v.id[-1])) if isinstance(v,MicrophoneDefinition) else v for v in d.devices))
        result=recording_session(isolated).render()
        self.assertFalse(any(c.source.device=='b' and c.target.device=='mic-a' for c in result.plan.effective_studio.routing))
        shared=recording_session().render()
        self.assertTrue(np.any(shared.pcm[:result.frames]!=result.pcm))

    def test_acoustic_diagram_uses_capture_labels_and_schematic_edges(self):
        for style in EquipmentLayoutStyle:
            with self.subTest(style=style):
                d=recording_definition()
                if style is EquipmentLayoutStyle.COMPOUND:
                    d=replace(d,devices=tuple(replace(v,power_displays=(DisplayElement('power','Output',DisplayKind.METER,signal=SignalRef((v.id,),'out')),)) if v.id!='mix' else replace(v,channels=v.channels[:1]) for v in d.devices if v.id!='mic-b'),connections=d.connections[:1])
                session=recording_session(replace(d,layout_style=style))
                links=[c for c in session.plan.layout.connections if c.kind is PortKind.ACOUSTIC]
                self.assertEqual(len(links),2 if style is EquipmentLayoutStyle.COMPOUND else 4)
                for c in links:
                    self.assertIn('m /',acoustic_label(session.plan.effective_studio,c))
                    self.assertIn('deg',acoustic_label(session.plan.effective_studio,c))
                    self.assertIsNone(c.cable_metres);self.assertFalse(c.terminal_paths)

    def test_factories_are_injected_and_identity_changes(self):
        class CapturingMic(MicrophoneFactory):
            implementation_id='test.microphone-v1'
            received=[]
            def create(self,d):self.received.append(d.id);return super().create(d)
        class CapturingConsole(StereoMixerFactory):
            implementation_id='test.console-v1'
            received=[]
            def create(self,d):self.received.append(d.id);return super().create(d)
        class Config(EquipmentStudioConfig):
            def get_microphone_factory_class(self):return CapturingMic
            def get_stereo_mixer_factory_class(self):return CapturingConsole
        actual=recording_session(config=Config).render();expected=recording_session().render()
        self.assertEqual(actual.wav,expected.wav);self.assertNotEqual(actual.render_id,expected.render_id)
        self.assertEqual(set(CapturingMic.received),{'mic-a','mic-b'});self.assertEqual(CapturingConsole.received,['mix'])

    def test_export_failure_preserves_destination_and_input_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'master.wav';path.write_bytes(b'original')
            with patch('submediant.microphone_dsp.MicrophoneResponseAudio.process_block',side_effect=RuntimeError('capture failure')):
                with self.assertRaisesRegex(RuntimeError,'capture failure'):recording_session().export(path)
            self.assertEqual(path.read_bytes(),b'original')
            self.assertEqual(list(Path(directory).iterdir()),[path])
            with self.assertRaises(ValueError):recording_session().export(path,inputs=(path,))


if __name__=='__main__':unittest.main()
