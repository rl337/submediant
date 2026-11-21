#!/usr/bin/env python3
"""Explicit, slow acceptance check: both singles, full exports, and references.

Run from the repository root after installing .[video] and FFmpeg.
All generated media/caches/proofs/report stay under build/.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SINGLES = {
    'tumble': 'songs/nikolai-rimsky-korsakov/flight-of-the-bumblebee/arrangements/tumble-of-the-bumblebee',
    'mountain': 'songs/edvard-grieg/in-the-hall-of-the-mountain-king/arrangements/violin-harmony',
}


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def check_movie(movie, audio, frames, directory, prefix):
    with wave.open(str(audio), 'rb') as src:
        assert (src.getframerate(),src.getsampwidth(),src.getnchannels()) == (24000,2,1)
        expected = src.readframes(src.getnframes())
    decoded = run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],
                  stdout=subprocess.PIPE).stdout
    assert decoded == expected, f'{movie}: decoded audio differs'
    count = math.ceil(frames*24/24000)
    progress = run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy',
                    '-f','null','-progress','pipe:1','-'],capture_output=True,text=True).stdout
    assert int(re.findall(r'frame=(\d+)',progress)[-1]) == count
    selected = [0, 12*24, 120*24, count-1]
    select = '+'.join(f'eq(n,{i})' for i in selected)
    result = run(['ffmpeg','-nostdin','-v','info','-y','-i',str(movie),'-map','0:v:0',
                  '-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',
                  str(directory/f'{prefix}-%02d.png')],capture_output=True,text=True)
    timestamps = [float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',result.stderr)]
    assert len(timestamps) == 4, timestamps
    assert all(abs(t-i/24)<.0001 for t,i in zip(timestamps,selected)), timestamps
    return dict(samples=len(expected)//2, wavSha256=sha256(audio.read_bytes()).hexdigest(),
                pcmSha256=sha256(expected).hexdigest(), audioSeconds=frames/24000,
                videoFrames=count, videoSeconds=count/24, proofTimes=timestamps,
                decodedAudioSampleExact=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse',action='store_true',help='Reuse existing new exports; still render both references')
    parser.add_argument('--studio',type=Path,help='Shared studio descriptor for both singles')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/full-song-verification')
    args=parser.parse_args()
    out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    report={}
    for name, relative in SINGLES.items():
        source=ROOT/relative;seq=json.loads((source/'sequence.json').read_text())
        audio=out/f'{name}.wav';movie=out/f'{name}.mp4'
        if not args.reuse:
            command=[sys.executable,'-m','submediant','audio',str(source/'sequence.json'),str(audio),'--video',str(movie)]
            if args.studio: command+=['--studio',str(args.studio.resolve())]
            run(command)
        actual=check_movie(movie,audio,seq['outputFrames'],out,name)
        assert actual['wavSha256']==seq['expectedWavSha256']
        # Copy the unmodified reference script so its HERE-relative caches stay
        # in build/. The canonical graph, cover and approved WAV are explicit.
        reference=out/f'{name}-reference';reference.mkdir(exist_ok=True)
        for filename in ('render-patchboard.py','cue-sheet.json'):
            if (source/filename).exists():shutil.copyfile(source/filename,reference/filename)
        ref_movie=reference/'reference.mp4'
        run([sys.executable,str(reference/'render-patchboard.py'),'--graph',str(source/'sequence.json'),
             '--wav',str(audio),'--cover',str(source/'cover.png'),'--out',str(ref_movie),'--prepare'])
        run([sys.executable,str(reference/'render-patchboard.py'),'--graph',str(source/'sequence.json'),
             '--wav',str(audio),'--cover',str(source/'cover.png'),'--out',str(ref_movie)])
        actual['reference']=check_movie(ref_movie,audio,seq['outputFrames'],out,f'{name}-reference')
        # H.264 is lossy; compare placement/content rather than PNG byte hashes.
        # The entire dedicated case area must match closely at every proof time.
        regions={'case':(1280,145,1680,540), 'scope':(599,554,1232,679),
                 'sources':(20,80,1030,265), 'rhythm':(20,340,1200,520),
                 'chapter':(86,656,519,684)}
        errors={key:[] for key in regions}
        for i in range(1,5):
            with Image.open(out/f'{name}-{i:02d}.png') as a, Image.open(out/f'{name}-reference-{i:02d}.png') as b:
                assert a.size==b.size==(1680,720)
                for key,box in regions.items():
                    aa=np.asarray(a.crop(box),dtype=np.float64)
                    bb=np.asarray(b.crop(box),dtype=np.float64)
                    errors[key].append(float(np.abs(aa-bb).mean()))
        assert all(max(values)<2 for values in errors.values()), errors
        actual['regionMeanAbsolutePixelErrors']=errors
        report[name]=actual
        (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({name:actual}),flush=True)
    print(out/'verification.json')


if __name__=='__main__':
    main()
