"""Qualify accepted physical Cedar retention and staged optional performance video."""
from dataclasses import replace
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.observation_plan_model import SampleRequirement,ProductionPreset,ProductionObjective
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.observation_bundle import ObservationBundleService
from submediant.observation_views import RetainedEquipmentView
from submediant.studio_video import VideoOptions

ROOT=Path(__file__).resolve().parents[1]


def cedar_fixture():
    source=json.loads((ROOT/'examples/performance/cedar-jazz/studio.json').read_text())
    scene=RoomScene.load(ROOT/'studios/rooms/padded-booth.room.json')
    studio=RoomCaptureConfig().compile(EquipmentStudioDefinition.from_dict(source),scene)
    notes=[dict(id='pluck-'+str(i),startFrame=i*2400,durationFrames=1500,pitch=p,velocity=.35,voice='string-'+str(i+1)) for i,p in enumerate((40,45,50,55,59,64))]
    song=MusicalSong.from_dict(dict(format='submediant.performance',version=1,title='Physical Cedar observation fixture',sampleRate=24000,durationFrames=18000,parts=[dict(id='guitar',family='string',notes=notes)]))
    binding=PerformanceBinding.load(ROOT/'examples/performance/cedar-jazz/binding.json')
    return EquipmentStudio(studio).session(song,binding),scene


class CedarObservationProfileTests(unittest.TestCase):
    def test_physical_cedar_parity_all_strings_and_reopened_view(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);first,scene=cedar_fixture();expected={}
            with first.export(root/'direct.wav') as result:
                for port in ('out','dry','sympathetic',*(f'string-{i}' for i in range(1,7))):
                    values=result.signals[SignalRef(('guitar',),port)].read_slice(0,17000);expected[port]=values
                    self.assertTrue(np.isfinite(values).all())
                    if port.startswith('string-'):self.assertGreater(np.max(np.abs(values)),0)
                wav_hash=result.wav_sha256
            second,scene=cedar_fixture();injector=get_injector(EquipmentObservationConfig());rec=injector.inject(EquipmentObservationRecorder)
            prepared=rec.prepare(second,scene,preset=ProductionPreset.INSTRUMENT)
            self.assertIs(prepared.inputs.brief.objective,ProductionObjective.INSTRUMENT)
            rec.record(second,prepared,root/'bundle',root/'recorded.wav')
            from submediant.equipment_dsp import EquipmentFactories
            with patch.object(EquipmentFactories,'factory_for',side_effect=AssertionError('DSP')),injector.inject(ObservationBundleService).open(root/'bundle') as reader:
                self.assertEqual(reader.fragments['source'].audio_hash,wav_hash);self.assertTrue(reader.observation_data_ready)
                for port,values in expected.items():
                    acquisition=next(a for a in reader.plan.acquisitions if isinstance(a.data,SampleRequirement) and a.subject.path==('guitar',) and a.subject.port==port)
                    np.testing.assert_array_equal(reader.read(acquisition.id,0,17000)[:,0],values)
                view=RetainedEquipmentView.from_reader(reader,rate=24000)
                self.assertEqual(len(view.studio.devices),4)
    def test_failed_observation_keeps_previous_video_and_removes_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session,scene=cedar_fixture();rec=get_injector(EquipmentObservationConfig()).inject(EquipmentObservationRecorder)
            prepared=rec.prepare(session,scene);video=root/'previous.mp4';video.write_bytes(b'previous valid output')
            def fake_video(result,audio,staged,**kwargs):result.copy_wav(audio);Path(staged).write_bytes(b'new staged movie')
            with patch.object(session.video.encoder,'preflight'),patch.object(session.video,'render',side_effect=fake_video),patch.object(rec.bundles,'append',side_effect=RuntimeError('observer failed')):
                with self.assertRaisesRegex(RuntimeError,'observer failed'):rec.record(session,prepared,root/'bundle',root/'source.wav',video=video,video_options=VideoOptions())
            self.assertEqual(video.read_bytes(),b'previous valid output');self.assertFalse(list(root.glob('.observed-video-*')));self.assertTrue((root/'source.wav').is_file())


    def test_video_rejects_authored_inputs_and_pending_master_before_execution(self):
        from submediant.mastering_model import MasteringSettings
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session,scene=cedar_fixture();rec=get_injector(EquipmentObservationConfig()).inject(EquipmentObservationRecorder)
            prepared=rec.prepare(session,scene)
            song=root/'song.json';song.write_bytes(b'authored song');session.song=replace(session.song,source_path=song)
            studio=root/'studio.json';studio.write_bytes(b'authored studio');session.studio=replace(session.studio,source_path=studio)
            binding=root/'binding.json';binding.write_bytes(b'authored binding');session.binding=replace(session.binding,source_path=binding)
            cover=root/'cover.png';cover.write_bytes(b'authored cover')
            for i,input in enumerate((song,studio,binding,cover)):
                before=input.read_bytes()
                with self.subTest(input=input.name),patch.object(session,'export',side_effect=AssertionError('must fail before render')),self.assertRaises(ValueError):
                    rec.record(session,prepared,root/('bundle-'+str(i)),root/('audio-'+str(i)+'.wav'),video=input)
                self.assertEqual(input.read_bytes(),before)
            pending=rec.prepare(session,scene,master_settings=MasteringSettings())
            with patch.object(session,'export',side_effect=AssertionError('must fail before render')),self.assertRaisesRegex(ValueError,'unmastered'):
                rec.record(session,pending,root/'master-bundle',root/'audio.wav',video=root/'master.mp4')
            self.assertFalse((root/'master-bundle').exists())
