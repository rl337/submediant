#!/usr/bin/env python3
"""Render the one-drum-mic rock recording and verify stereo, observations and video."""
import argparse
from hashlib import sha256
import json
import math
import re
from pathlib import Path
import subprocess
import wave
import numpy as np
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding,MicrophoneDefinition
from submediant.component_model import SignalRef,PortKind,RATE
from submediant.studio_video import VideoOptions

ROOT=Path(__file__).resolve().parents[1]


def run(command,**kwargs):return subprocess.run(command,check=True,**kwargs)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/recording-ensemble')
    parser.add_argument('--fps',type=int,default=6)
    parser.add_argument('--audio-only',action='store_true')
    args=parser.parse_args();output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    paths=(ROOT/'examples/performance/session-ensemble.song.json',ROOT/'studios/session-ensemble.equipment.json',ROOT/'examples/performance/session-ensemble.binding.json')
    before={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths}
    definition=EquipmentStudioDefinition.load(paths[1]);studio=EquipmentStudio(definition)
    session=studio.session(MusicalSong.load(paths[0]),PerformanceBinding.load(paths[2]))
    mics=tuple(d for d in definition.devices if isinstance(d,MicrophoneDefinition))
    assert len(mics)==4 and len(next(m for m in mics if m.id=='drums-mic').arrivals)==4
    assert {e.source.device for e in definition.emitters}=={'rhythm-amp','lead-amp','bass-amp','drums'}
    assert all(len(m.arrivals)==4 for m in mics)
    audio=output/'session.wav';movie=None if args.audio_only else output/'session.mp4'
    print('Rendering stereo ensemble'+(' and video' if movie else ''),flush=True)
    with session.export(audio,movie,options=VideoOptions(fps=args.fps)) as result:
        peaks=[0.,0.];sums=[0.,0.];different=False
        for start in range(0,result.frames,65536):
            stop=min(result.frames,start+65536)
            actual=[result.signals[SignalRef(('mix',),p)][start:stop] for p in ('left','right')]
            for i,side in enumerate(('left','right')):
                summed=np.zeros(stop-start)
                for name in ('rhythm','lead','bass','drums'):summed+=result.signals[SignalRef(('mix',name),side)][start:stop]
                np.testing.assert_array_equal(actual[i],summed*.7)
                assert np.isfinite(actual[i]).all()
                peaks[i]=max(peaks[i],float(np.max(np.abs(actual[i]),initial=0)))
                sums[i]+=float(np.dot(actual[i],actual[i]))
            different|=bool(np.any(actual[0]!=actual[1]))
        assert different and all(0<p<1 for p in peaks)
        for instrument in ('rhythm','lead','bass'):
            assert not np.any(result.signals[SignalRef((instrument,),'out')][:60000])
        assert np.any(result.signals[SignalRef(('drums-mic',),'out')][:60000])
        for piece in ('kick','snare','high-tom','low-tom','floor-tom','hi-hat','crash','ride'):
            assert SignalRef(('drums',),piece) in result.signals
        assert len([c for c in result.layout.connections if c.kind is PortKind.ACOUSTIC])==16
        with wave.open(str(audio),'rb') as wav:
            assert (wav.getnchannels(),wav.getframerate(),wav.getnframes())==(2,RATE,result.frames)
            assert wav.readframes(result.frames)==result.pcm.tobytes()
        board=session.video.boards.create(result,session.song.title,session.plan.effective_studio,None,definition.skin)
        for seconds in (0,3,35,55,79):board.frame(seconds*args.fps,args.fps).save(output/f'proof-{seconds:02d}.png')
        report=dict(wavSha256=result.wav_sha256,renderId=result.render_id,frames=result.frames,seconds=result.frames/RATE,
            channels=['left','right'],sampleRate=RATE,peaks=peaks,rms=[math.sqrt(s/result.frames) for s in sums],
            canvas=[result.layout.width,result.layout.height],signals=len(result.signals),displays=len(result.layout.placements),
            microphoneCount=len(mics),drumMicrophones=['drums-mic'],acousticPaths=16,sourceHashes=before,
            modelScope='Ideal signed first-order polar patterns, authored direct arrivals; whole kit is one emitter; no room reflections',
            deliveryScope='24 kHz stereo; native 48 kHz, durable recording publication and room illustration remain later work')
        if movie:
            decoded=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],stdout=subprocess.PIPE).stdout
            assert decoded==result.pcm.tobytes()
            progress=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],capture_output=True,text=True).stdout
            frame_count=int(re.findall(r'frame=(\d+)',progress)[-1])
            assert frame_count==math.ceil(result.frames*args.fps/RATE)
            selected=tuple(dict.fromkeys((0,3*args.fps,35*args.fps,55*args.fps,79*args.fps,frame_count-1)))
            select='+'.join(f'eq(n,{index})' for index in selected)
            proofs=run(['ffmpeg','-v','info','-y','-i',str(movie),'-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',str(output/'decoded-proof-%02d.png')],capture_output=True,text=True)
            times=[float(t) for t in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',proofs.stderr)]
            assert len(times)==len(selected) and all(abs(t-index/args.fps)<.0001 for t,index in zip(times,selected))
            from PIL import Image,ImageChops,ImageStat
            errors=[]
            for number,index in enumerate(selected,1):
                reference=board.frame(index,args.fps)
                with Image.open(output/f'decoded-proof-{number:02d}.png') as decoded_image:
                    assert decoded_image.size==reference.size
                    error=max(ImageStat.Stat(ImageChops.difference(reference,decoded_image.convert('RGB'))).mean)
                assert error<3, (index,error)
                errors.append(error)
            playback=output/'session-playback.mp4'
            run(['ffmpeg','-v','error','-y','-i',str(movie),'-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-movflags','+faststart',str(playback)])
            samples=np.frombuffer(run(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1'],stdout=subprocess.PIPE).stdout,dtype='<f4')
            assert np.isfinite(samples).all() and np.max(np.abs(samples))>.001
            report.update(decodedAudioSampleExact=True,videoFrames=frame_count,fps=args.fps,playbackPeak=float(np.max(np.abs(samples))),
                decodedProofTimes=times,decodedProofMeanChannelErrors=errors)
        directory=result.signals.directory
    assert not directory.exists()
    assert before=={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths}
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'verification.json',flush=True)


if __name__=='__main__':main()
