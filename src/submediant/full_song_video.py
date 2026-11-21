"""Full-song video observes one verified playback, without detailed node replays."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from .full_video_config import event_key
from .video_model import VideoDefinition, load_video_definition
from .sequence import RATE, js_round, replay, require
from .output_paths import check_output_paths as _check_paths


class SongSignals:
    """Read-only placement observer; retain bounded lanes, then reduce to meters."""
    def __init__(self, config, drum_gain, fps=24):
        require(type(fps) is int and 1 <= fps <= 120, 'Invalid video FPS')
        self.config, self.drum_gain, self.fps = config, drum_gain, fps
        self.routing = {(s.bus.value,s.bundle,s.asset):g.id for g in config.groups for s in g.sources}
        self.drum_ids = {g.id for g in config.groups if g.bus.value=='drums'}

    def begin(self, frames):
        self.frames = frames
        self.levels = {}
        self.pcm = np.empty(0, dtype='<i2')
        self.lanes = {g.id:np.zeros(frames,np.int32) for g in self.config.groups}

    def placement(self, event, at, samples):
        stop = min(self.frames, at + len(samples))
        if at < stop:
            self.lanes[self.routing[event_key(event)]][at:stop] += samples[:stop-at]

    def final_busses(self, **signals):
        self.pcm = np.array(signals['output'], dtype='<i2')
        self.levels = {}
        count = (self.frames*self.fps+RATE-1)//RATE
        starts = np.arange(count, dtype=np.int64)*RATE//self.fps
        for key, samples in (*self.lanes.items(), *signals.items()):
            if key in self.drum_ids:
                samples = js_round(samples.astype(np.float64)*self.drum_gain)
            # The references pad the final meter window with silence. Keep the
            # same mapping, but use rational sample boundaries at arbitrary FPS.
            energy = np.add.reduceat(np.square(samples, dtype=np.float64), starts)
            widths = (np.arange(count, dtype=np.int64)+1)*RATE//self.fps-starts
            rms = np.sqrt(energy/widths)/32768
            levels = np.clip((20*np.log10(np.maximum(1e-6, rms))+53)/44, 0, 1).astype(np.float32)
            release = .86 if key in self.drum_ids | {'kit','room'} else .90
            for i in range(1, count):
                levels[i] = max(levels[i], levels[i-1]*release)
            self.levels[key] = levels
        self.lanes.clear()



def _preflight_encoder():
    require(shutil.which('ffmpeg') is not None, 'Video rendering requires FFmpeg on PATH (libx264 and ALAC)')
    try:
        from PIL import Image  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("Video rendering requires Pillow: pip install '.[video]'") from exc
    result = subprocess.run(['ffmpeg','-nostdin','-hide_banner','-encoders'],
                            capture_output=True, text=True)
    require(result.returncode == 0 and 'libx264' in result.stdout and ' alac ' in result.stdout,
            'FFmpeg must provide libx264 and ALAC encoders')


def _render_song(sequence, audio, video, *, renderer, boards, encoder, sequence_path=None, config_path=None, cover=None, title=None, fps=24, skin='atomcore'):
    """Stage WAV and MP4 from a single replay; publish only after successful encode.

    Each replacement is atomic, but two output paths are not a joint transaction.
    Existing destinations survive playback, painting, and encoder failures.
    """
    from .song_model import SongData
    song=SongData.from_dict(sequence)
    from .skin_model import legacy_skin
    skin = legacy_skin(skin)
    audio, video = Path(audio), Path(video)
    if sequence_path is not None:
        sequence_path = Path(sequence_path)
        adjacent = sequence_path.with_name('full-video.json')
        if config_path is None and adjacent.is_file():
            config_path = adjacent
        adjacent = sequence_path.with_name('cover.png')
        if cover is None and adjacent.is_file():
            cover = adjacent
    _check_paths([sequence_path, config_path, cover], [audio, video])
    encoder.preflight()
    from .visual import load_cover
    config_data = json.loads(Path(config_path).read_text(encoding='utf-8')) if config_path else None
    config = load_video_definition(song, config_data, title=title or song.title or 'Untitled sequence')
    cover_image = load_cover(cover) if cover else None
    observer = SongSignals(config, song.drum_gain, fps)
    for dest in (audio, video):
        dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.submediant-', dir=audio.parent) as adir, \
         tempfile.TemporaryDirectory(prefix='.submediant-', dir=video.parent) as vdir:
        wav = Path(adir)/'master.wav'
        mp4 = Path(vdir)/'result.mp4'
        errors = Path(vdir)/'ffmpeg.log'
        print('Rendering verified song audio and observing signals…', file=sys.stderr, flush=True)
        wav.write_bytes(renderer.render(song, signals=observer))
        board = boards.create(cover_image, config, observer.pcm, fps, skin)
        width, height = board.base.size
        count = len(observer.levels['output'])
        command = ['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                   '-s',f'{width}x{height}','-r',str(fps),'-i','pipe:0','-i',str(wav),
                   '-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','6',
                   '-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','alac',
                   '-metadata',f"title={config.title}",'-movflags','+faststart',str(mp4)]
        with errors.open('wb') as log:
            proc = encoder.start(command, stdin=subprocess.PIPE, stderr=log)
            try:
                for i in range(count):
                    proc.stdin.write(board.frame(i, observer.pcm, observer.levels).tobytes())
                    if i % (fps*20) == 0 or i == count-1:
                        print(f'Video {i+1}/{count} frames ({min(len(observer.pcm)/RATE,(i+1)/fps):.2f}s)',
                              file=sys.stderr, flush=True)
                proc.stdin.close()
                status = proc.wait()
            except BrokenPipeError:
                proc.wait()
                raise RuntimeError('FFmpeg failed: '+errors.read_text(errors='replace')) from None
            finally:
                if proc.poll() is None:
                    proc.kill(); proc.wait()
                if not proc.stdin.closed:
                    try:
                        proc.stdin.close()
                    except OSError:
                        pass
            if status:
                raise RuntimeError('FFmpeg failed: '+errors.read_text(errors='replace'))
        wav.replace(audio)
        mp4.replace(video)
    return audio, video


def render_song(sequence,audio,video,*,sequence_path=None,config_path=None,cover=None,title=None,fps=24,skin=None,studio=None):
    """Compatibility facade: perform song data using a selected reusable studio."""
    from .studio import Studio
    from .song_model import SongData
    from .studio_video import VideoOptions
    return (studio or Studio()).session(SongData.from_dict(sequence)).render_video(audio,video,
        VideoOptions(skin,fps,sequence_path,config_path,cover,title))
