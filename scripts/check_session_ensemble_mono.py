#!/usr/bin/env python3
"""Render/verify the extended ensemble, its actual stems, clock and playback audio."""
import argparse
from hashlib import sha256
import json,math,re,subprocess,sys,wave
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def run(command,**kwargs): return subprocess.run(command,check=True,**kwargs)

def main():
    from submediant.equipment_studio import EquipmentStudio
    from submediant.equipment_model import EquipmentStudioDefinition
    from submediant.performance_model import MusicalSong,PerformanceBinding
    from submediant.component_model import SignalRef
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse',action='store_true')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/session-ensemble-mono')
    args=parser.parse_args();output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    source=ROOT/'examples/performance/session-ensemble.song.json';studio=ROOT/'studios/session-ensemble-mono.equipment.json';binding=ROOT/'examples/performance/session-ensemble.binding.json'
    before={str(p):sha256(p.read_bytes()).hexdigest() for p in (source,studio,binding)}
    audio=output/'session.wav';movie=output/'session.mp4'
    command=[sys.executable,'-m','submediant','audio',str(source),str(audio),'--studio',str(studio),'--binding',str(binding),'--video',str(movie),'--fps','12']
    if not args.reuse: run(command)
    session=EquipmentStudio(EquipmentStudioDefinition.load(studio)).session(MusicalSong.load(source),PerformanceBinding.load(binding))
    with session.export(output/'verification-master.wav') as result:
        assert result.wav==audio.read_bytes()
        hashes={};levels={}
        for ref,reader in result.signals.items():
            digest=sha256();energy=0
            for window in reader.iter_chunks(): digest.update(window.tobytes());energy+=float(np.dot(window,window))
            key='/'.join((*ref.path,ref.port));hashes[key]=digest.hexdigest()
            if len(ref.path)==1 or ref.path[0]=='mix' and len(ref.path)==2: levels[key]=20*math.log10(max(math.sqrt(energy/len(reader)),1e-12))
        for instrument in ('rhythm','lead','bass'):
            reader=result.signals[SignalRef((instrument,),'out')]
            assert not np.any(reader[:60000]) and np.any(reader[60000:120000])
        feature_start,feature_end=780000,1260000
        lead_notes=next(p.notes for p in session.song.parts if p.id=='lead')
        lead=next(d for d in result.plan.effective_studio.devices if d.id=='lead')
        amp=next(d for d in result.plan.effective_studio.devices if d.id=='lead-amp')
        release_end=max(n.end_frame for n in lead_notes if n.start_frame<feature_start)+lead.tail_frames+amp.tail_frames
        lead_channel=result.signals[SignalRef(('mix','lead'),'out')]
        assert release_end<feature_end and not np.any(lead_channel[release_end:feature_end])
        assert np.any(lead_channel[feature_end:feature_end+60000])
        bass_channel=result.signals[SignalRef(('mix','bass'),'out')]
        assert all(np.any(bass_channel[start:start+60000]) for start in range(feature_start,feature_end,60000))
        assert np.any(result.signals[SignalRef(('drums','snare','wires'),'noise')][:])
        assert hashes['drums/hi-hat/resonance/out']!=hashes['drums/hi-hat/wash/out']
        assert len(result.signals)>150 and result.signals.resident_samples<=30_000_000
        mixer=next(d for d in result.plan.effective_studio.devices if d.id=='mix')
        for channel in mixer.channels:
            route=next(c for c in result.plan.effective_studio.connections if c.target.device=='mix' and c.target.port==channel.id)
            source_reader=result.signals[SignalRef((route.source.device,),route.source.port)]
            post=result.signals[SignalRef(('mix',channel.id),'out')]
            for start in range(0,len(post),65536):
                stop=min(len(post),start+65536);actual=post[start:stop];expected_channel=np.zeros(stop-start)
                values=source_reader[start:stop]
                expected_channel[:len(values)]=values*route.gain.as_dsp_float()*10**(channel.input_db.as_dsp_float()/20)*channel.trim.as_dsp_float()*channel.gain.as_dsp_float()
                np.testing.assert_array_equal(actual,expected_channel)
        for piece in ('kick','snare','high-tom','low-tom','floor-tom','hi-hat','crash','ride'):
            assert SignalRef(('drums',),piece) in result.signals
            assert SignalRef(('mix',piece),'out') in result.signals
        with wave.open(str(audio),'rb') as stream:
            assert (stream.getframerate(),stream.getsampwidth(),stream.getnchannels())==(24000,2,1)
            expected=stream.readframes(stream.getnframes())
        decoded=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],stdout=subprocess.PIPE).stdout
        assert decoded==expected==result.pcm.tobytes()
        progress=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],capture_output=True,text=True).stdout
        frames=int(re.findall(r'frame=(\d+)',progress)[-1]);assert frames==math.ceil(result.frames*12/24000)
        selected=(0,36,480,642,930,frames-1)
        select='+'.join(f'eq(n,{i})' for i in selected)
        proof=run(['ffmpeg','-v','info','-y','-i',str(movie),'-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',str(output/'proof-%02d.png')],capture_output=True,text=True)
        times=[float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',proof.stderr)]
        assert len(times)==len(selected) and all(abs(t-i/12)<.0001 for t,i in zip(times,selected))
        playback=output/'session-playback.mp4'
        run(['ffmpeg','-v','error','-y','-i',str(movie),'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(playback)])
        payload=run(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1'],stdout=subprocess.PIPE).stdout
        samples=np.frombuffer(payload,dtype='<f4');assert np.isfinite(samples).all() and np.max(np.abs(samples))>.01
        assert abs(len(samples)/2/48000-result.frames/24000)<.05
        run(['ffmpeg','-v','error','-y','-i',str(audio),'-c:a','libmp3lame','-b:a','192k',str(output/'session.mp3')])
        report=dict(command=command,wavSha256=result.wav_sha256,renderId=result.render_id,samples=result.frames,seconds=result.frames/24000,
            authoredSeconds=session.song.duration_frames/24000,videoFrames=frames,fps=12,decodedAudioSampleExact=True,playbackAudio='AAC-LC 48 kHz stereo',
            playbackPeak=float(np.max(np.abs(samples))),signalCount=len(result.signals),signalHashes=hashes,stemRmsDbfs=levels,
            visibleDisplays=len(result.layout.placements),declaredParameters=sum(len(d.parameter_projection.resolved.values) if d.parameter_projection else 0 for d in result.plan.effective_studio.devices),
            bassFeatureSeconds=[feature_start/24000,feature_end/24000],leadSilenceVerifiedAfterSeconds=release_end/24000,
            proofTimes=times,canvas=[result.layout.width,result.layout.height],sourceHashes=before,
            pocketCompatibility='tests/test_clean_percussion.py compares original tuning and exact WAV',
            modelScope='Authored procedural session kit, not measured hardware samples')
        directory=result.signals.directory
    assert not directory.exists()
    assert before=={str(p):sha256(p.read_bytes()).hexdigest() for p in (source,studio,binding)}
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'verification.json')

if __name__=='__main__': main()
