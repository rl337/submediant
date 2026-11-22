"""Native ensemble rendering, exact video verification and playback copies."""
from contextlib import contextmanager
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave
import numpy as np

from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef,require
from submediant.studio_video import VideoOptions

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'examples/performance/xylophone-trio'
OUTPUT=ROOT/'build/xylophone-equipment'


@contextmanager
def encoder_path(binary):
    if binary is None:
        require(shutil.which('ffmpeg') is not None,'Video requires ffmpeg on PATH or --ffmpeg /path/to/binary')
        yield
    else:
        binary=binary.resolve();require(binary.is_file() and os.access(binary,os.X_OK),'Invalid ffmpeg executable')
        prior=os.environ.get('PATH','')
        with tempfile.TemporaryDirectory(prefix='submediant-encoder-') as directory:
            (Path(directory)/'ffmpeg').symlink_to(binary)
            os.environ['PATH']=directory+os.pathsep+prior
            try:yield
            finally:os.environ['PATH']=prior


def verify_video(wav,movie,frames):
    with wave.open(str(wav),'rb') as source: expected=source.readframes(source.getnframes())
    command=lambda args:subprocess.run(['ffmpeg','-v','error',*args],check=True,capture_output=True)
    decoded=command(['-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1']).stdout
    require(decoded==expected,'Video ALAC differs from complete WAV PCM')
    progress=command(['-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-']).stdout.decode()
    count=int(re.findall(r'frame=(\d+)',progress)[-1])
    require(count==math.ceil(frames*12/24000),'Video frame clock differs')
    playback=movie.with_name(movie.stem+'-playback.mp4')
    command(['-y','-i',str(movie),'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low',
             '-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(playback)])
    samples=np.frombuffer(command(['-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1']).stdout,dtype='<f4')
    require(np.isfinite(samples).all() and .001<np.max(np.abs(samples))<1,'Invalid AAC playback level')
    require(abs(len(samples)/96000-frames/24000)<.05,'AAC duration differs')
    for second in (1,5,9,15.75,16.5):
        command(['-y','-ss',str(second),'-i',str(movie),'-frames:v','1',str(movie.with_name(f'{movie.stem}-{second:g}s.png'))])
    return dict(decodedAlacExact=True,videoFrames=count,aacPeak=float(np.max(np.abs(samples))),playback=str(playback))


def render(video=False):
    OUTPUT.mkdir(parents=True,exist_ok=True)
    song=MusicalSong.load(SOURCE/'song.json');binding=PerformanceBinding.load(SOURCE/'binding.json')
    pins=json.loads((SOURCE/'pins.json').read_text()) if (SOURCE/'pins.json').exists() else None
    records=[]
    for mallet in ('hardrubber','rosewood'):
        definition=EquipmentStudioDefinition.load(SOURCE/f'{mallet}.equipment.json')
        session=EquipmentStudio(definition).session(song,binding)
        wav=OUTPUT/f'{mallet}.wav';movie=OUTPUT/f'{mallet}.mp4'
        with session.export(wav,movie if video else None,options=VideoOptions(fps=12)) as result:
            data=dict(mallet=mallet,wavSha256=result.wav_sha256,renderId=result.render_id,frames=result.frames,
                      signals=len(result.signals),layout=[result.layout.width,result.layout.height])
            # Meters observe distinct bar waveforms; the final hit rings past its
            # authored note-off at 15.75 s and remains in the complete export.
            low=result.signals[SignalRef(('xylo','bars'),'bar-65')]
            high=result.signals[SignalRef(('xylo','bars'),'bar-77')]
            require(np.max(np.abs(low[378000:390000]))>0 and np.max(np.abs(high[378000:390000]))>0,'Final dyad tail missing')
            data['barSignalSha256']={str(p):sha256(result.signals[SignalRef(('xylo','bars'),f'bar-{p}')][:].astype('<f8').tobytes()).hexdigest() for p in range(65,84)}
        if pins is not None:require(data['wavSha256']==pins[mallet]['wavSha256'] and data['renderId']==pins[mallet]['renderId'],'Native ensemble pin changed')
        if video:
            # Exercise the ordinary public CLI on the serialized files too.
            independent=OUTPUT/f'{mallet}-cli.wav';env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
            subprocess.run([sys.executable,'-m','submediant','audio',str(SOURCE/'song.json'),str(independent),
                '--studio',str(SOURCE/f'{mallet}.equipment.json'),'--binding',str(SOURCE/'binding.json')],check=True,env=env)
            require(independent.read_bytes()==wav.read_bytes(),'CLI/audio-only differs from video execution')
            data.update(verify_video(wav,movie,data['frames']))
        records.append(data);print(json.dumps({k:v for k,v in data.items() if k!='barSignalSha256'}),flush=True)
    require(records[0]['wavSha256']!=records[1]['wavSha256'],'Both mallets should differ')
    (OUTPUT/('video-verification.json' if video else 'verification.json')).write_text(json.dumps(records,indent=2)+'\n')


def run(action,ffmpeg=None):
    if action=='video':
        with encoder_path(ffmpeg):render(video=True)
    elif action in ('render','check'):
        if action=='check':require((SOURCE/'pins.json').is_file(),'Native ensemble pins not yet recorded')
        render()
    else:raise ValueError('Unknown equipment study action')
