#!/usr/bin/env python3
"""Explicit, slow acceptance check: original fixtures and full exports.

Run from the repository root after installing .[video] and FFmpeg.
All generated media/caches/proofs/report stay under build/.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = {
    'zigzag-fill': 'tests/fixtures/zigzag-fill.sequence.json',
    'tabletop': 'examples/tabletop.sequence.json',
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
    selected = sorted({0, (count-1)//3, 2*(count-1)//3, count-1})
    select = '+'.join(f'eq(n,{i})' for i in selected)
    result = run(['ffmpeg','-nostdin','-v','info','-y','-i',str(movie),'-map','0:v:0',
                  '-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',
                  str(directory/f'{prefix}-%02d.png')],capture_output=True,text=True)
    timestamps = [float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',result.stderr)]
    assert len(timestamps) == len(selected), timestamps
    assert all(abs(t-i/24)<.0001 for t,i in zip(timestamps,selected)), timestamps
    return dict(samples=len(expected)//2, wavSha256=sha256(audio.read_bytes()).hexdigest(),
                pcmSha256=sha256(expected).hexdigest(), audioSeconds=frames/24000,
                videoFrames=count, videoSeconds=count/24, proofTimes=timestamps,
                decodedAudioSampleExact=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse',action='store_true',help='Reuse existing verified-fixture exports')
    parser.add_argument('--studio',type=Path,help='Shared studio descriptor for both singles')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/full-song-verification')
    args=parser.parse_args()
    out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    report={}
    for name, relative in FIXTURES.items():
        source=ROOT/relative;seq=json.loads(source.read_text())
        audio=out/f'{name}.wav';movie=out/f'{name}.mp4'
        if not args.reuse:
            command=[sys.executable,'-m','submediant','audio',str(source),str(audio),'--video',str(movie)]
            if args.studio: command+=['--studio',str(args.studio.resolve())]
            run(command)
        actual=check_movie(movie,audio,seq['outputFrames'],out,name)
        assert actual['wavSha256']==seq['expectedWavSha256']
        report[name]=actual
        (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({name:actual}),flush=True)
    print(out/'verification.json')


if __name__=='__main__':
    main()
