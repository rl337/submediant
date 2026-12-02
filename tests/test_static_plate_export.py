"""Actual retained PCM export, native plate lineage and publication failure ownership."""
from dataclasses import replace
from pathlib import Path
import io,json,math,struct,subprocess,sys,tempfile,time,unittest,wave
from types import SimpleNamespace
from unittest.mock import patch
from pyiv import get_injector
from submediant.static_plate_model import *
from submediant.static_plate_export import StaticPlateConfig,StaticPlateExporter,StaticPlateLimits,_wave_info,_pcm_digest
from submediant.static_plate_tools import SvgPlateRasterizer,PlateRasterizerOptions,PlateEncoderOptions,PlateVideoEncoder
from submediant.static_plate_artwork import StaticPlateArtwork
from submediant.static_plate_pcm import PlatePcmWave
from submediant.equipment_representation_model import EquipmentViewRequest as Request,RepresentationFamily as F,ViewSize
from submediant.observation_plan_model import ProductionView as V
from submediant.observation_bundle import ObservationBundleService
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.production_audio import file_hash
from submediant.mastering_model import MasteringSettings
from submediant.master_meter import MeterOptions
from test_equipment_observations import session_fixture,ROOT

FFMPEG=ROOT/'build/recording-tools/ffmpeg'


class TestRasterizer(SvgPlateRasterizer):
    def preflight(self):return dict(implementation='fixture-rasterizer-unqualified',version=1)
    def render(self,svg,png):
        from PIL import Image,ImageDraw
        image=Image.new('RGB',(854,480),'white');ImageDraw.Draw(image).rectangle((30,30,400,200),fill='black');image.save(png)


class TestConfig(StaticPlateConfig):
    def get_plate_rasterizer_class(self):return TestRasterizer
    def get_plate_encoder_options(self):return PlateEncoderOptions(str(FFMPEG),timeout_seconds=30)


def one_plate(frames,*,stage='mix',offset=0,outro=0):
    plate=EquipmentPlate('one','Static equipment snapshot',V.CAPTURE,(Request('guitar',('guitar',),F.SCHEMATIC,ViewSize(800,450)),),24000,0,1000)
    holds=(PlateHold('one',frames-outro),PlateHold('one',outro)) if outro else (PlateHold('one',frames),)
    return StaticPlatePlan('Retained static export',stage,(plate,),holds,PlateAudioMode.SILENT_OUTRO if outro else PlateAudioMode.SILENT_INTRO if offset else PlateAudioMode.DURING_AUDIO,offset,outro)


class PortablePlatePcmTests(unittest.TestCase):
    def test_classic_extensible_and_terminal_odd_data_matrix(self):
        for width,channels,frames,extensible,pad in ((2,2,4,False,True),(3,2,3,True,True),(3,1,1,False,False),(3,1,3,True,True)):
            with self.subTest(width=width,channels=channels,frames=frames,extensible=extensible,pad=pad),tempfile.TemporaryDirectory() as tmp:
                payload=bytes((i%256 for i in range(width*channels*frames)))
                fmt=struct.pack('<HHIIHH',0xfffe if extensible else 1,channels,24000,24000*channels*width,channels*width,width*8)
                if extensible:fmt+=struct.pack('<HHI',22,width*8,3 if channels==2 else 4)+bytes.fromhex('0100000000001000800000aa00389b71')
                body=b'WAVEfmt '+struct.pack('<I',len(fmt))+fmt+b'data'+struct.pack('<I',len(payload))+payload+(b'\0' if pad and len(payload)%2 else b'')
                path=Path(tmp)/'audio.wav';path.write_bytes(b'RIFF'+struct.pack('<I',len(body))+body)
                with patch('wave.open',side_effect=AssertionError('Must not depend on host wave reader')):
                    with PlatePcmWave(path) as reader:
                        self.assertEqual(reader.info['frames'],frames);self.assertEqual(reader.readframes(frames+1),payload);self.assertEqual(reader.readframes(1),b'')
                broken=bytearray(path.read_bytes());broken[4:8]=struct.pack('<I',1);path.write_bytes(broken)
                with self.assertRaises(ValueError):PlatePcmWave(path)


class StaticPlateExportTests(unittest.TestCase):
    def recording(self,root,*,master=False):
        session,scene=session_fixture()
        class Config(EquipmentObservationConfig):
            def get_meter_options(self):return MeterOptions(str(FFMPEG))
        injector=get_injector(Config());recorder=injector.inject(EquipmentObservationRecorder);store=injector.inject(ObservationBundleService)
        prepared=recorder.prepare(session,scene,master_settings=MasteringSettings() if master else None)
        recorder.record(session,prepared,root/'observations',root/'source.wav')
        if master:recorder.master(prepared,root/'observations',root/'master.wav')
        return store
    def test_actual_pcm16_pcm24_and_explicit_timeline_matrix(self):
        if not FFMPEG.is_file():self.skipTest('Qualified local FFmpeg unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=self.recording(root,master=True);exporter=get_injector(TestConfig()).inject(StaticPlateExporter)
            before={str(p.relative_to(root)):file_hash(p) for p in root.rglob('*') if p.is_file()}
            from submediant.equipment_dsp import EquipmentFactories
            with patch.object(EquipmentFactories,'factory_for',side_effect=AssertionError('DSP')),store.open(root/'observations') as reader:
                for stage,name,offset,outro in (('mix','source.wav',0,0),('master','master.wav',4,0),('mix','source.wav',0,4),('master','master.wav',0,4)):
                    with self.subTest(stage=stage,offset=offset,outro=outro):
                        info=_wave_info(root/name);fps=2;total=((info['frames']+offset*info['rate']//fps)*fps+info['rate']-1)//info['rate']+outro
                        destination=root/f'{stage}-{offset}-{outro}'
                        result=exporter.export(reader,one_plate(total,stage=stage,offset=offset,outro=outro),FlatPlateOutput(854,480,fps),root/name,destination)
                        self.assertTrue(result['verification']['allPcmSamplesMatched']);self.assertEqual(result['costs']['residentRgbFrames'],1)
                        self.assertEqual(result['verification']['decodedVideoFrames'],total);self.assertEqual(result['verification']['bits'],16 if stage=='mix' else 24)
                        with PlatePcmWave(destination/'soundtrack.wav',max_seconds=600) as delivered,PlatePcmWave(root/name) as source:
                            self.assertEqual(delivered.readframes(offset*info['rate']//fps),bytes(offset*info['rate']//fps*info['channels']*info['bytesPerSample']))
                            while True:
                                values=source.readframes(4096)
                                if not values:break
                                self.assertEqual(delivered.readframes(len(values)//info['channels']//info['bytesPerSample']),values)
                            self.assertEqual(delivered.readframes(1),b'')
                        self.assertEqual(result['timeline']['outroVideoFrames'],outro)
            self.assertEqual(before,{p:file_hash(root/p) for p in before})
    def test_failures_and_nonconsuming_encoder_preserve_inputs(self):
        if not FFMPEG.is_file():self.skipTest('Qualified local FFmpeg unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=self.recording(root);info=_wave_info(root/'source.wav');frames=math.ceil(info['frames']*2/info['rate']);plan=one_plate(frames)
            exporter=get_injector(TestConfig()).inject(StaticPlateExporter)
            with store.open(root/'observations') as reader:
                failures=[(root/'observations'/'nested',root/'source.wav',plan),(root/'alias',root/'source.wav',replace(plan,audio_stage='capture'))]
                for destination,audio,p in failures:
                    with self.subTest(destination=destination),self.assertRaises(ValueError):exporter.export(reader,p,FlatPlateOutput(854,480,2),audio,destination)
                wrong=root/'wrong.wav';wrong.write_bytes((root/'source.wav').read_bytes()+b'changed')
                with self.assertRaises(ValueError):exporter.export(reader,plan,FlatPlateOutput(854,480,2),wrong,root/'bad-hash')
                before=file_hash(root/'source.wav')
                for error in (RuntimeError('rasterization failed'),KeyboardInterrupt()):
                    with self.subTest(error=type(error).__name__),patch.object(exporter.rasterizer,'render',side_effect=error),self.assertRaises(type(error)):
                        exporter.export(reader,plan,FlatPlateOutput(854,480,2),root/'source.wav',root/'failed')
                    self.assertFalse((root/'failed').exists());self.assertFalse(list(root.glob('.static-plates-*')))
                class Hanging(PlateVideoEncoder):
                    def start(self,command,*,stdin,stderr):return subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'],stdin=stdin,stderr=stderr)
                hanging=Hanging(PlateEncoderOptions(str(FFMPEG),timeout_seconds=1));exporter.encoder=hanging;start=time.monotonic()
                with self.assertRaisesRegex(ValueError,'timed out'):exporter.export(reader,plan,FlatPlateOutput(854,480,2),root/'source.wav',root/'hung')
                self.assertLess(time.monotonic()-start,8);self.assertFalse((root/'hung').exists());self.assertFalse(list(root.glob('.static-plates-*')))
                self.assertEqual(file_hash(root/'source.wav'),before)
    def test_room_uses_retained_geometry_without_compiler_and_rejects_wrong_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=self.recording(root);art=get_injector(TestConfig()).inject(StaticPlateArtwork)
            from submediant.room_capture import RoomCaptureCompiler
            with store.open(root/'observations') as reader,patch.object(RoomCaptureCompiler,'compile',side_effect=AssertionError('recapture')):
                plate=RoomPlate('room','Booth sources and microphones','capture-geometry','capture-routing')
                rendered=art.render(reader,plate,FlatPlateOutput(1920,1080,12),audio_stage='mix')
                self.assertIn('Padded left wall',rendered.svg);self.assertIn('booth-mic',rendered.svg);self.assertIn('sceneId',rendered.metadata['content'])
                for bad in (replace(plate,geometry='source-graph'),replace(plate,capture='mix-routing')):
                    with self.subTest(plate=bad),self.assertRaises(ValueError):art.render(reader,bad,FlatPlateOutput(1920,1080,12),audio_stage='mix')
                with self.assertRaises(ValueError):art.render(reader,plate,FlatPlateOutput(854,480,12),audio_stage='mix')


    def test_working_and_intro_disk_budgets_fail_before_artwork(self):
        if not FFMPEG.is_file():self.skipTest('Qualified local FFmpeg unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=self.recording(root);exporter=get_injector(TestConfig()).inject(StaticPlateExporter)
            info=_wave_info(root/'source.wav');fps=2;normal=one_plate(math.ceil(info['frames']*fps/info['rate']))
            with store.open(root/'observations') as reader,patch.object(exporter.artwork,'render',side_effect=AssertionError('Budget must precede drawing')):
                exporter.limits=StaticPlateLimits(max_working_bytes=128*1024**2)
                with self.assertRaisesRegex(ValueError,'working budget'):exporter.export(reader,normal,FlatPlateOutput(3840,2160,2),root/'source.wav',root/'working-failed')
                exporter.limits=StaticPlateLimits(max_asset_bytes=8*1024**2)
                intro=one_plate(normal.holds[0].frames+590*fps,offset=590*fps)
                with patch('submediant.static_plate_export.shutil.disk_usage',return_value=SimpleNamespace(free=20*1024**2)),self.assertRaisesRegex(ValueError,'scheduled audio'):
                    exporter.export(reader,intro,FlatPlateOutput(854,480,2),root/'source.wav',root/'disk-failed')
                self.assertFalse(list(root.glob('.static-plates-*')));self.assertFalse((root/'disk-failed').exists())

    def test_missing_tools_and_unrelated_room_context_are_explicit(self):
        with self.assertRaisesRegex(ValueError,'rasterizer'):SvgPlateRasterizer(PlateRasterizerOptions(('/missing-static-rasterizer',))).preflight()
        with self.assertRaisesRegex(ValueError,'FFmpeg'):PlateVideoEncoder(PlateEncoderOptions('/missing-static-ffmpeg')).preflight()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=self.recording(root);art=get_injector(TestConfig()).inject(StaticPlateArtwork)
            with store.open(root/'observations') as reader,self.assertRaisesRegex(ValueError,'unrelated'):
                art.render(reader,RoomPlate('room','Unrelated room','capture-geometry','capture-routing'),FlatPlateOutput(1920,1080,12),audio_stage='editorial')
