"""Fast full-song observation, metadata, timing, and lossless export regressions."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from submediant.cli import main
from submediant.full_song_video import SongSignals, render_song
from submediant.full_video_config import default_config, validate_config
from submediant.video_model import load_video_definition
from submediant.sequence import replay
from submediant.studio import Studio, StudioConfig
from submediant.studio_instruments import GraphInstrument
from test_audio_trace import asset, sequence_fixture, wav


class FullSongVideoTests(unittest.TestCase):
    def test_observation_uses_rounded_placements_and_actual_buses_without_reexecution(self):
        s, expected = sequence_fixture()
        # Nested legacy Soundscape with trimmed overlaps, fractional milli gain,
        # both bus placements, and a room window boundary.
        s['events'][0].update(gain=250, gainMode='milli', trimStartFrames=1)
        s['events'].append(dict(s['events'][0], bus='drums', gain=125, offsetFrames=36))
        s['events'].append(dict(s['events'][-1], offsetFrames=37))
        s['drumGain'] = .731
        expected = np.zeros(140, np.int32)
        contributions = []
        for e in s['events']:
            a = np.zeros(140, np.int32)
            # patch contains 24 silence samples followed by 24 +32767 samples
            start = e['offsetFrames'] + 24 - e['trimStartFrames']
            value = int(np.floor(32767*e['gain']/(1000 if e['gainMode']=='milli' else 1)+.5))
            a[start:e['offsetFrames']+48-e['trimStartFrames']] = value
            contributions.append(a)
        drums = np.floor((contributions[2]+contributions[3])*.731+.5).astype(np.int32)
        expected = contributions[0]+contributions[1]+2*drums  # identity room return
        s['expectedWavSha256'] = sha256(wav(expected)).hexdigest()
        config = load_video_definition(s)
        observer = SongSignals(config, s['drumGain'], fps=29)
        recorded = {}
        original_final = observer.final_busses
        def capture(**signals):
            self.assertTrue(all(not x.flags.writeable for x in signals.values()))
            recorded.update({k:v.copy() for k,v in signals.items()})
            original_final(**signals)
        observer.final_busses = capture
        class CountedGraph(GraphInstrument):
            def render(self,patch,library=()):
                calls.append(patch.id)
                return super().render(patch,library)
        class CountedStudio(StudioConfig):
            def get_graph_instrument_class(self): return CountedGraph
        calls=[];studio=Studio(config_type=CountedStudio)
        ordinary=replay(s,studio=studio)
        ordinary_calls=len(calls);self.assertGreater(ordinary_calls,0)
        calls.clear()
        self.assertEqual(replay(s,signals=observer,studio=studio),ordinary)
        self.assertEqual(len(calls),ordinary_calls)
        np.testing.assert_array_equal(recorded['music'], contributions[0]+contributions[1])
        np.testing.assert_array_equal(recorded['kit'], drums)
        np.testing.assert_array_equal(recorded['room'], drums)
        np.testing.assert_array_equal(observer.pcm, expected)
        self.assertEqual(observer.lanes, {})
        self.assertEqual(len(observer.levels['output']), 1)

    def test_negative_pcm_and_milli_rounding_are_observed_after_gain(self):
        s, _ = sequence_fixture()
        values = np.array([-32768,-3,-1,1,3,32767],np.int32)
        s['assets']={'pcm':[asset(dict(id='signed',kind='Wiggle',schemaVersion=1,
                                     rendererVersion='wiggle-pcm-v1',
                                     audio=dict(sampleRate=24000,samples=values.tolist())))]}
        s['events']=[dict(s['events'][0],bundle='pcm',rootId='signed',offsetFrames=0,
                          gainMode='milli',gain=500,trimStartFrames=1,trimEndFrames=5)]
        expected=np.zeros(140,np.int32);expected[:4]=[-1,0,1,2]
        s['expectedWavSha256']=sha256(wav(expected)).hexdigest()
        observer=SongSignals(load_video_definition(s),1)
        placement=observer.placement
        def capture(event,at,samples):
            np.testing.assert_array_equal(samples,[-1,0,1,2])
            self.assertFalse(samples.flags.writeable)
            placement(event,at,samples)
        observer.placement=capture
        self.assertEqual(replay(s,signals=observer),wav(expected))
        np.testing.assert_array_equal(observer.pcm,expected)

    def test_meter_sample_clock_and_partial_final_window(self):
        s, _ = sequence_fixture()
        observer = SongSignals(load_video_definition(s), 1, fps=29)
        n = 24000+17
        observer.begin(n)
        signal = np.zeros(n, np.int32)
        signal[24000:] = 32767
        observer.final_busses(music=signal, kit=signal*0, room=signal*0, output=signal)
        self.assertEqual(len(observer.levels['output']), 30)
        self.assertTrue(np.all(observer.levels['output'][:29] == 0))
        self.assertGreater(observer.levels['output'][-1], 0)

    def test_config_membership_controls_and_chapters(self):
        s, _ = sequence_fixture()
        base = default_config(s, 'Song')
        for change, error in [
            (lambda c:c['groups'].append(copy.deepcopy(c['groups'][0])), 'group ID'),
            (lambda c:c['groups'][0]['sources'].append(c['groups'][0]['sources'][0]), 'Ambiguous'),
            (lambda c:c['groups'][0]['sources'][0].update(root='absent'), 'Unknown placed'),
            (lambda c:c.update(chapters=[dict(frame=1,name='late')]), 'frame zero'),
            (lambda c:c.update(chapters=[dict(frame=0,name='a'),dict(frame=0,name='b')]), 'sorted'),
            (lambda c:c['groups'][0].update(representative=dict(bundle='rack',root='patch',nodes=['bad'])), 'recipe asset'),
            (lambda c:c.update(groups=None), 'video groups'),
            (lambda c:c['groups'].__setitem__(0,None), 'group fields'),
            (lambda c:c.update(chapters=[dict(frame='0',name='opening')]), 'chapter frames'),
        ]:
            data = copy.deepcopy(base); change(data)
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                validate_config(s, data)
        # All checked-in custom references resolve exact source and node IDs.
        for path in Path('songs').glob('*/*/arrangements/*/full-video.json'):
            sequence = json.loads(path.with_name('sequence.json').read_text())
            self.assertEqual(len(validate_config(sequence,json.loads(path.read_text()))['groups']), 10)

    def test_default_overflow_and_empty_source_bus(self):
        s, _ = sequence_fixture()
        s['events'] = [dict(s['events'][0],bus='drums',bundle=f'b{i}') for i in range(7)]
        s['assets'] = {f'b{i}':s['assets']['rack'] for i in range(7)}
        config = validate_config(s)
        self.assertEqual(len(config['groups']), 5)
        self.assertEqual(config['groups'][-1]['label'], 'OTHER SOURCES')
        self.assertTrue(all(g['bus']=='drums' for g in config['groups']))
        self.assertEqual(sum(len(g['sources']) for g in config['groups']), 7)
        self.assertEqual(config['controls'], {'room':[]})

    def test_observer_reuse_resets_observations_even_after_failure(self):
        s, _ = sequence_fixture()
        observer=SongSignals(load_video_definition(s),s['drumGain'])
        first=replay(s,signals=observer)
        pcm=observer.pcm.copy();levels=copy.deepcopy(observer.levels)
        self.assertEqual(replay(s,signals=observer),first)
        np.testing.assert_array_equal(observer.pcm,pcm)
        for key in levels:
            np.testing.assert_array_equal(observer.levels[key],levels[key])
        s['expectedWavSha256']='0'*64
        with self.assertRaisesRegex(ValueError,'WAV SHA-256 mismatch'):
            replay(s,signals=observer)
        self.assertEqual(observer.levels,{})
        self.assertEqual(len(observer.pcm),0)

    def test_path_aliases_and_missing_dependencies_preserve_outputs(self):
        s, _ = sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); audio = root/'master.wav'; video = root/'song.mp4'
            audio.write_bytes(b'approved master'); video.write_bytes(b'approved video')
            with self.assertRaisesRegex(ValueError, 'different files'):
                render_song(s,audio,audio)
            alias = root/'alias'; alias.symlink_to(audio)
            with self.assertRaisesRegex(ValueError, 'different files'):
                render_song(s,audio,alias)
            with patch('submediant.full_song_video.shutil.which',return_value=None), \
                 self.assertRaisesRegex(ValueError, 'FFmpeg'):
                render_song(s,audio,video)
            self.assertEqual(audio.read_bytes(),b'approved master')
            self.assertEqual(video.read_bytes(),b'approved video')

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_invalid_config_cover_and_hash_never_publish_outputs(self):
        s, _ = sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);audio=root/'song.wav';video=root/'song.mp4'
            audio.write_bytes(b'old wav');video.write_bytes(b'old movie')
            config=root/'full-video.json';config.write_text('{"version":99}')
            with patch('submediant.full_song_video.replay') as execution, \
                 self.assertRaisesRegex(ValueError,'config version'):
                render_song(s,audio,video,config_path=config)
            execution.assert_not_called()
            cover=root/'cover.png';cover.write_bytes(b'broken image')
            with patch('submediant.full_song_video.replay') as execution, \
                 self.assertRaisesRegex(ValueError,'cover art'):
                render_song(s,audio,video,cover=cover)
            execution.assert_not_called()
            changed=copy.deepcopy(s);changed['expectedWavSha256']='0'*64
            with self.assertRaisesRegex(ValueError,'WAV SHA-256 mismatch'):
                render_song(changed,audio,video)
            self.assertEqual(audio.read_bytes(),b'old wav')
            self.assertEqual(video.read_bytes(),b'old movie')
            self.assertEqual(list(root.glob('.submediant-*')),[])

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_full_runtime_lossless_audio_fallback_and_failed_encoder(self):
        s, expected = sequence_fixture()
        s['frames'] = s['outputFrames'] = 13*24000+17
        extended = np.pad(expected,(0,s['frames']-len(expected)))
        s['expectedWavSha256'] = sha256(wav(extended)).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); audio=root/'song.wav'; video=root/'song.mp4'
            # Low FPS makes a >12 second integration inexpensive. 29 FPS and
            # partial-window signal timing are tested separately above.
            render_song(s,audio,video,title='Masking tape fallback',fps=1)
            self.assertEqual(audio.read_bytes(),wav(extended))
            decoded=subprocess.run(['ffmpeg','-v','error','-i',str(video),'-map','0:a:0',
                                    '-f','s16le','pipe:1'],capture_output=True,check=True).stdout
            self.assertEqual(decoded,extended.astype('<i2').tobytes())
            progress=subprocess.run(['ffmpeg','-v','error','-i',str(video),'-map','0:v:0',
                                     '-c','copy','-f','null','-progress','pipe:1','-'],
                                    capture_output=True,text=True,check=True).stdout
            self.assertIn('frame=14\n',progress)
            saved_audio,saved_video=audio.read_bytes(),video.read_bytes()
            real_popen = subprocess.Popen
            def fail(command, **kwargs):
                return real_popen(['ffmpeg','-invalid-option'], **kwargs)
            with patch('submediant.full_song_video.subprocess.Popen',side_effect=fail), \
                 patch('submediant.full_song_video._preflight_encoder'), \
                 self.assertRaisesRegex(RuntimeError,'FFmpeg failed'):
                render_song(s,audio,video,fps=1)
            self.assertEqual(audio.read_bytes(),saved_audio)
            self.assertEqual(video.read_bytes(),saved_video)
            self.assertEqual(list(root.glob('.submediant-*')), [])
            # A painter exception after the encoder consumed several frames
            # must also terminate it and preserve existing destinations.
            from submediant.full_song_board import Atomcore
            frame=Atomcore.frame
            processes=[]
            def track_process(*args,**kwargs):
                process=real_popen(*args,**kwargs);processes.append(process)
                return process
            def fail_drawing(board,i,*args):
                if i==2:
                    raise RuntimeError('painter failed midstream')
                return frame(board,i,*args)
            with patch.object(Atomcore,'frame',fail_drawing), \
                 patch('submediant.full_song_video.subprocess.Popen',side_effect=track_process), \
                 patch('submediant.full_song_video._preflight_encoder'), \
                 self.assertRaisesRegex(RuntimeError,'painter failed midstream'):
                render_song(s,audio,video,fps=1)
            self.assertTrue(processes and all(p.poll() is not None for p in processes))
            self.assertEqual(audio.read_bytes(),saved_audio)
            self.assertEqual(video.read_bytes(),saved_video)
            self.assertEqual(list(root.glob('.submediant-*')), [])

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_cli_uses_single_replay_and_does_not_require_sidecar(self):
        s, expected = sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); source=root/'sequence.json'; source.write_text(json.dumps(s))
            from submediant.sequence_execution import SequenceRenderer
            calls=[]
            class CountedRenderer(SequenceRenderer):
                def render(self,*args,**kwargs):
                    calls.append(True)
                    return super().render(*args,**kwargs)
            class CountedStudio(StudioConfig):
                def get_sequence_renderer_class(self): return CountedRenderer
            for skin in ('atomcore','led-city'):
                calls.clear()
                with self.subTest(skin=skin):
                    self.assertEqual(main(['audio',str(source),str(root/'song.wav'),
                                           '--video',str(root/'song.mp4'),'--skin',skin],
                                          studio=Studio(config_type=CountedStudio)),0)
                    self.assertEqual(len(calls),1)
                self.assertEqual((root/'song.wav').read_bytes(),wav(expected))
                decoded=subprocess.run(['ffmpeg','-v','error','-i',str(root/'song.mp4'),
                                        '-map','0:a:0','-f','s16le','pipe:1'],
                                       capture_output=True,check=True).stdout
                self.assertEqual(decoded,expected.astype('<i2').tobytes())

    def test_skin_selection_preserves_default_and_cover(self):
        from PIL import Image
        from submediant.full_song_board import Atomcore
        s, _ = sequence_fixture()
        config=load_video_definition(s)
        signals=SongSignals(config,s['drumGain']);replay(s,signals=signals)
        cover=Image.new('RGB',(32,32),'red')
        images={}
        for skin in (None,'atomcore','vacuum-tube-core','led-city'):
            kwargs={} if skin is None else dict(skin=skin)
            images[skin]=Atomcore(cover,config,signals.pcm,24,**kwargs).frame(0,signals.pcm,signals.levels)
        self.assertEqual(images[None].tobytes(),images['atomcore'].tobytes())
        self.assertEqual(images['vacuum-tube-core'].tobytes(),images['atomcore'].tobytes())
        self.assertNotEqual(images['led-city'].tobytes(),images['atomcore'].tobytes())
        for image in images.values():
            self.assertEqual(image.size,(1680,720))
            self.assertEqual(image.crop((1425,280,1550,420)).tobytes(),
                             Image.new('RGB',(125,140),'red').tobytes())

    def test_invalid_or_audio_only_skin_fails_before_playback(self):
        s, _ = sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'sequence.json';source.write_text(json.dumps(s))
            audio=root/'song.wav';video=root/'song.mp4'
            audio.write_bytes(b'previous wav');video.write_bytes(b'previous movie')
            with patch('submediant.full_song_video.replay') as execution, \
                 self.assertRaisesRegex(ValueError,'Unknown skin'):
                render_song(s,audio,video,skin='unknown')
            execution.assert_not_called()
            with patch('submediant.cli.replay') as execution:
                self.assertEqual(main(['audio',str(source),str(audio),'--skin','led-city']),2)
            execution.assert_not_called()
            self.assertEqual(audio.read_bytes(),b'previous wav')
            self.assertEqual(video.read_bytes(),b'previous movie')
