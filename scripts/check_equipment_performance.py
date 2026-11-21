#!/usr/bin/env python3
"""Render both equipment studios, prove PCM/timing/panel coverage, write build/ evidence."""
from hashlib import sha256
import argparse
import gc
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

import numpy as np

ROOT=Path(__file__).resolve().parents[1]


def run(command,**kwargs): return subprocess.run(command,check=True,**kwargs)


def visibility_manifest(result):
    layout=result.layout
    return dict(declaredDisplayCount=len(result.plan.display_ids),hiddenDisplayCount=len(layout.visibility.field_keys),
        hiddenComponentCount=len(layout.visibility.component_paths),hiddenConnectionCount=len(layout.visibility.connections),
        visibility=[dict(path='/'.join(r.path),title=r.component.panel.title if r.component.panel else r.component.label,
            controller='/'.join(r.controller),fields=['/'.join((*path,id_)) for path,id_ in r.fields]) for r in layout.visibility.hidden],
        hiddenConnections=[dict(scope='/'.join(r.scope),controller='/'.join(r.controller),
            source=[r.connection.source.child,r.connection.source.port],target=[r.connection.target.child,r.connection.target.port]) for r in layout.visibility.connections],
        declaredDisplays=['/'.join((*id_.path,id_.element)) for id_ in result.plan.display_ids],
        visibleDisplays=['/'.join((*p.id.path,p.id.element)) for p in layout.placements])


def main():
    from submediant.equipment_studio import EquipmentStudio
    from submediant.equipment_model import EquipmentStudioDefinition
    from submediant.performance_model import MusicalSong,PerformanceBinding
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse',action='store_true',help='Reuse existing masters; verify PCM, timing and playback copies again')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/equipment-verification')
    args=parser.parse_args()
    source=ROOT/'examples/performance/slide-study.song.json';before=source.read_bytes()
    output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    report={}
    for name in ('cedar','neon'):
        studio_path=ROOT/f'studios/{name}-room.equipment.json'
        binding_path=ROOT/f'examples/performance/{name}.binding.json'
        audio=output/f'{name}-solo.wav';movie=output/f'{name}-solo.mp4'
        command=[sys.executable,'-m','submediant','audio',str(source),str(audio),'--studio',str(studio_path),
            '--binding',str(binding_path),'--video',str(movie),'--fps','12']
        if not args.reuse: run(command)
        session=EquipmentStudio(EquipmentStudioDefinition.load(studio_path)).session(MusicalSong.load(source),PerformanceBinding.load(binding_path))
        from submediant.performance_execution import compile_performance
        session.plan=compile_performance(session.song,session.studio,session.binding,session.layout,video=True)
        result=session.render()
        assert result.wav==audio.read_bytes()
        result.layout.validate_coverage(result.plan.display_ids)
        result.layout.validate_connections(session.studio,session.binding)
        with wave.open(str(audio),'rb') as wav:
            assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())==(24000,1,2)
            expected=wav.readframes(wav.getnframes())
        decoded=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],stdout=subprocess.PIPE).stdout
        assert expected==decoded==result.pcm.tobytes()
        progress=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],capture_output=True,text=True).stdout
        frames=int(re.findall(r'frame=(\d+)',progress)[-1]);assert frames==math.ceil(result.frames*12/24000)
        bent=[n for p in session.song.parts for n in p.notes if n.bends]
        final_bend=max(bent,key=lambda n:n.start_frame) if bent else None
        bend_frame=(final_bend.start_frame+final_bend.duration_frames//2)*12//24000 if final_bend else frames//2
        selected=tuple(dict.fromkeys((0,min(72,frames-1),frames*4//5,min(bend_frame,frames-1),frames-1)))
        select='+'.join(f'eq(n,{n})' for n in selected)
        proof=run(['ffmpeg','-v','info','-y','-i',str(movie),'-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',
            str(output/f'{name}-proof-%02d.png')],capture_output=True,text=True)
        times=[float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',proof.stderr)]
        assert len(times)==len(selected) and all(abs(t-i/12)<.0001 for t,i in zip(times,selected))
        playback=output/f'{name}-solo-playback.mp4'
        run(['ffmpeg','-nostdin','-v','error','-y','-i',str(movie),'-map','0:v:0','-map','0:a:0',
            '-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-ar','48000','-ac','2',
            '-movflags','+faststart',str(playback)])
        playback_audio=run(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1'],stdout=subprocess.PIPE).stdout
        samples=np.frombuffer(playback_audio,dtype='<f4')
        assert np.isfinite(samples).all() and np.max(np.abs(samples))>.001
        playback_seconds=len(samples)/2/48000
        assert abs(playback_seconds-result.frames/24000)<.05
        report[name]=dict(command=command,playback=str(playback),playbackAudio='AAC-LC 48 kHz stereo',
            playbackPeak=float(np.max(np.abs(samples))),playbackSeconds=playback_seconds,
            presentations={mode:sum(p.presentation.value==mode for p in result.layout.placements) for mode in ('standard','compact','tiny')},
            **visibility_manifest(result),
            textBlocks=len(result.layout.text_flows),textConnections=sum(c.text_flow is not None for c in result.layout.connections),
            dividerCrossings=sum(len(result.layout.divider_crossings(c)) for c in result.layout.connections),renderId=result.render_id,wavSha256=result.wav_sha256,samples=result.frames,
            seconds=result.frames/24000,videoFrames=frames,fps=12,decodedAudioSampleExact=True,displayCount=len(result.layout.placements),
            proofTimes=times,canvas=[result.layout.width,result.layout.height],
            groupCount=len(result.layout.groups),connectionCount=len(result.layout.connections),
            )
        del result,session,samples,playback_audio,decoded,expected
        gc.collect()
    assert report['cedar']['wavSha256']!=report['neon']['wavSha256']
    assert source.read_bytes()==before
    report['scoreSha256']=sha256(before).hexdigest()
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'verification.json')


if __name__=='__main__': main()
