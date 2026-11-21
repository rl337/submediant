"""Typed skin ownership, rendering, and studio selection precedence."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import unittest
from unittest.mock import patch

from submediant.skin_model import ATOMCORE, LED_CITY, SkinDefinition, resolve_skin
from submediant.studio import Studio, StudioConfig, StudioDefinition
from submediant.studio_video import VideoOptions, VideoRenderer
from submediant.song_model import SongData
from test_audio_trace import sequence_fixture


class RecordingVideo(VideoRenderer):
    def render(self,song,audio_renderer,audio,video,options):
        self.options=options
        return audio,video


class RecordingConfig(StudioConfig):
    def get_video_renderer_class(self): return RecordingVideo


class SkinModelTests(unittest.TestCase):
    def test_validated_immutable_models_and_legacy_alias(self):
        self.assertIs(resolve_skin('vacuum-tube-core'),ATOMCORE)
        self.assertIs(resolve_skin(LED_CITY),LED_CITY)
        from submediant.visual import SKINS
        self.assertEqual(SKINS['led-city'][0],'LED CITY')
        with self.assertRaises(TypeError): SKINS['led-city']=()
        with self.assertRaises(FrozenInstanceError): ATOMCORE.id='changed'
        colors=['#123456'];palette=replace(LED_CITY.full_song,source_colors=colors)
        colors[0]='#654321'
        self.assertEqual(palette.source_colors,('#123456',))
        for change in (dict(source_colors=[]),dict(ink='broken'),dict(source_colors=['red'])):
            with self.subTest(change=change),self.assertRaises(ValueError): replace(palette,**change)
        with self.assertRaises(ValueError): replace(LED_CITY.excerpt,source_colors=['#123456'])
        with self.assertRaises(ValueError): replace(LED_CITY,material='digital')
        with self.assertRaises(ValueError): resolve_skin('unknown')

    def test_custom_studio_skin_reaches_injected_board_factory_and_can_be_overridden(self):
        from submediant.studio_video import SongBoardFactory, VideoEncoder
        class RecordingBoards(SongBoardFactory):
            def create(self,cover,definition,pcm,fps,skin):
                self.skin=skin
                self.board=super().create(cover,definition,pcm,fps,skin)
                return self.board
        class StopEncoder(VideoEncoder):
            def preflight(self): pass
            def start(self,*args,**kwargs): raise RuntimeError('stop before encoding')
        class CustomConfig(StudioConfig):
            def get_board_factory_class(self): return RecordingBoards
            def get_video_encoder_class(self): return StopEncoder
        raw,_=sequence_fixture();song=SongData.from_dict(raw)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for color in ('#123456','#abcdef'):
                custom=replace(LED_CITY,id='studio-'+color[1:],full_song=replace(LED_CITY.full_song,
                    music=color,source_colors=[color]))
                session=Studio(replace(StudioDefinition(),default_skin=custom),CustomConfig).session(song)
                for override,expected in ((None,custom),('atomcore',ATOMCORE),(None,custom)):
                    with self.subTest(color=color,override=override),self.assertRaisesRegex(RuntimeError,'stop before encoding'):
                        session.render_video(root/'out.wav',root/'out.mp4',VideoOptions(skin=override))
                    self.assertIs(session.video.boards.skin,expected)
                    self.assertEqual(session.video.boards.board.colors['music'],expected.full_song.music)
                    self.assertEqual(list(root.iterdir()),[])

    def test_studio_defaults_and_explicit_overrides_reach_injected_renderer(self):
        raw,_=sequence_fixture();song=SongData.from_dict(raw)
        for default,override,expected in ((LED_CITY,None,LED_CITY),(LED_CITY,'atomcore',ATOMCORE),
                                          (ATOMCORE,'vacuum-tube-core',ATOMCORE)):
            with self.subTest(default=default.id,override=override):
                session=Studio(replace(StudioDefinition(),default_skin=default),RecordingConfig).session(song)
                session.render_video('unused.wav','unused.mp4',VideoOptions(skin=override))
                self.assertIs(session.video.options.skin,expected)
                self.assertEqual(session.render_audio(),Studio().session(song).render_audio())

    def test_descriptor_and_cli_selection(self):
        from submediant.cli import main
        data=dict(format='submediant.studio',version=1,id='digital-studio',skin='led-city')
        self.assertIs(StudioDefinition.from_dict(data).default_skin,LED_CITY)
        for bad in ('unknown',{},None):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                StudioDefinition.from_dict(dict(data,skin=bad))
        raw,_=sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'sequence.json';source.write_text(json.dumps(raw))
            descriptor=root/'studio.json';descriptor.write_text(json.dumps(data))
            for command in ('audio','video'):
                args=[command,str(source),str(root/'out.wav' if command=='audio' else root/'out.mp4'),
                      '--studio',str(descriptor)]
                if command=='audio': args+=['--video',str(root/'out.mp4')]
                target='submediant.studio_video.PillowVideoRenderer.render' if command=='audio' else 'submediant.visual.render_video'
                with self.subTest(command=command),patch(target) as render:
                    self.assertEqual(main(args),0)
                    selected=render.call_args.args[-1].skin if command=='audio' else render.call_args.kwargs['skin']
                    self.assertIs(selected,LED_CITY)

    def test_custom_skin_drives_both_painters_without_name_registration(self):
        from submediant.visual import Board
        from submediant.full_song_board import Atomcore
        from submediant.video_model import load_video_definition
        from submediant.full_song_video import SongSignals
        from submediant.sequence import replay
        custom=replace(LED_CITY,id='my-studio',name='MY STUDIO',
                       excerpt=replace(LED_CITY.excerpt,ink='#112233'),
                       full_song=replace(LED_CITY.full_song,music='#123456',ink='#abcdef'))
        trace=SimpleNamespace(nodes=[])
        excerpt=Board(trace,custom,'Fixture')
        self.assertEqual(excerpt.ink,'#112233');self.assertFalse(excerpt.tube)
        raw,_=sequence_fixture();definition=load_video_definition(raw)
        signals=SongSignals(definition,raw['drumGain']);replay(raw,signals=signals)
        board=Atomcore(None,definition,signals.pcm,24,skin=custom)
        self.assertEqual(board.colors['music'],'#123456');self.assertEqual(board.ink,'#abcdef')
        original=Atomcore(None,definition,signals.pcm,24,skin=LED_CITY)
        self.assertNotEqual(board.frame(0,signals.pcm,signals.levels).tobytes(),
                            original.frame(0,signals.pcm,signals.levels).tobytes())
