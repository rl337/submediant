"""Actual equipment video audio, panel meaning, failure cleanup and optional deps."""
from equipment_render_support import skin_factory
from dataclasses import replace
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.performance_model import MusicalSong
from submediant.studio_video import VideoOptions,VideoEncoder
from submediant.performance_video import PerformanceBoard
from submediant.component_model import DisplayKind
from test_equipment_performance import fixture


class EquipmentVideoTests(unittest.TestCase):
    def short_session(self,config=EquipmentStudioConfig):
        song,studio,binding=fixture()
        note=replace(song.parts[0].notes[0],duration_frames=1200)
        song=MusicalSong('Short clean solo',2400,(replace(song.parts[0],notes=(note,)),))
        return EquipmentStudio(studio,config).session(song,binding)

    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg required')
    def test_full_video_audio_and_clock_match_one_performance(self):
        with tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'song.wav';video=Path(directory)/'song.mp4'
            session=self.short_session();calls=[];original=session.renderer.render
            def render(*args,**kwargs): calls.append(1);return original(*args,**kwargs)
            session.renderer.render=render
            result=session.export(audio,video,options=VideoOptions(fps=4))
            self.assertEqual(len(calls),1)
            decoded=subprocess.run(['ffmpeg','-v','error','-i',str(video),'-map','0:a:0','-f','s16le','pipe:1'],stdout=subprocess.PIPE,check=True).stdout
            self.assertEqual(decoded,result.pcm.tobytes());self.assertEqual(audio.read_bytes(),result.wav)
            progress=subprocess.run(['ffmpeg','-v','error','-i',str(video),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],capture_output=True,text=True,check=True).stdout
            self.assertIn(f'frame={(result.frames*4+23999)//24000}',progress)

    def test_encoder_failure_preserves_outputs_and_session_remains_usable(self):
        class Failure(VideoEncoder):
            def preflight(self): pass
            def start(self,*args,**kwargs): raise RuntimeError('injected encoder failure')
        class FailureConfig(EquipmentStudioConfig):
            def get_video_encoder_class(self): return Failure
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);audio=root/'song.wav';video=root/'song.mp4'
            audio.write_bytes(b'master');video.write_bytes(b'movie')
            session=self.short_session(FailureConfig)
            with self.assertRaisesRegex(RuntimeError,'injected encoder failure'):
                session.export(audio,video,options=VideoOptions(fps=4))
            self.assertEqual(audio.read_bytes(),b'master');self.assertEqual(video.read_bytes(),b'movie')
            self.assertFalse(list(root.glob('.submediant-*')))
            self.assertEqual(session.render_audio(),session.render_audio())

    def test_meter_meaning_and_skin_changes_preserve_signal_references(self):
        from submediant.skin_model import LED_CITY
        session=self.short_session();result=session.render()
        a=PerformanceBoard(result,'Solo',session.studio,None,session.studio.skin,skin_factory())
        b=PerformanceBoard(result,'Solo',session.studio,None,LED_CITY,skin_factory())
        self.assertEqual(a.result.layout.element_ids,b.result.layout.element_ids)
        self.assertEqual([p.element.signal for p in a.result.layout.placements],[p.element.signal for p in b.result.layout.placements])
        placements=list(result.layout.placements);index=next(i for i,p in enumerate(placements) if p.element.signal and p.presentation.value=='standard')
        p=placements[index];placements[index]=replace(p,element=replace(p.element,kind=DisplayKind.METER))
        meter_result=replace(result,plan=replace(result.plan,layout=replace(result.layout,placements=tuple(placements))))
        meter=PerformanceBoard(meter_result,'Solo',session.studio,None,session.studio.skin,skin_factory())
        box=(p.box.x,p.box.y,p.box.x+p.box.width,p.box.y+p.box.height)
        self.assertNotEqual(a.frame(0,4).crop(box).tobytes(),meter.frame(0,4).crop(box).tobytes())

    def test_audio_only_process_does_not_import_pillow_or_need_ffmpeg(self):
        code='''
import sys
class NoPillow:
 def find_spec(self,fullname,path=None,target=None):
  if fullname=='PIL' or fullname.startswith('PIL.'): raise ImportError('Unexpected video dependency')
sys.meta_path.insert(0,NoPillow())
from submediant.equipment_studio import EquipmentStudio
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,PerformanceBinding
s=EquipmentStudio(EquipmentStudioDefinition.load('studios/cedar-room.equipment.json'))
r=s.session(MusicalSong.load('tests/fixtures/guitar-techniques.song.json'),PerformanceBinding.load('examples/performance/cedar.binding.json')).render()
assert r.wav[:4]==b'RIFF' and 'PIL' not in sys.modules
'''
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable,'-c',code],env=dict(os.environ,PATH=directory),check=True)
