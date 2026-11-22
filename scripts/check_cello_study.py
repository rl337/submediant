"""Slow acceptance: complete cello study, real observations and audio/video parity."""
from pathlib import Path
from dataclasses import asdict
import argparse,json,math,re,subprocess,sys,wave
import numpy as np
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef
ROOT=Path(__file__).resolve().parents[1]


def run(cmd,**kw):return subprocess.run(cmd,check=True,**kw)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reuse',action='store_true');parser.add_argument('--output-dir',type=Path,default=ROOT/'build/cello-study');args=parser.parse_args()
    out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    songpath=ROOT/'examples/performance/grain-and-ember.song.json';studiopath=ROOT/'studios/cello-room.equipment.json';bindingpath=ROOT/'examples/performance/grain-and-ember.binding.json'
    audio=out/'study.wav';movie=out/'study.mp4'
    command=[sys.executable,'-m','submediant','audio',str(songpath),str(audio),'--studio',str(studiopath),'--binding',str(bindingpath),'--video',str(movie),'--fps','12']
    if not args.reuse:run(command)
    song=MusicalSong.load(songpath);studio=EquipmentStudioDefinition.load(studiopath);binding=PerformanceBinding.load(bindingpath)
    session=EquipmentStudio(studio).session(song,binding)
    with session.export(out/'verification-master.wav') as result:
        assert result.wav==audio.read_bytes()
        assert song.duration_frames==60*24000 and result.frames==1487260
        assert len(result.signals)==40 and result.signals.resident_samples<=1000000
        pitched=result.signals[SignalRef(('cello',),'pitched')];bite=result.signals[SignalRef(('cello',),'bite')];body=result.signals[SignalRef(('cello',),'body')]
        assert not np.any(pitched[7*24000:8*24000]) and not np.any(bite[7*24000:8*24000])
        assert np.any(body[7*24000:round(7.5*24000)])
        assert not np.array_equal(pitched[:24000],bite[:24000])
        for id_ in ('string-2','string-3'):
            assert np.any(result.signals[SignalRef(('cello','strings',id_),'out')][32*24000:33*24000])
        master=result.signals[SignalRef(('master',),'out')]
        last=master[-240:];assert np.max(abs(last),initial=0)<1/65536
        peak=max(float(np.max(abs(x),initial=0)) for x in master.iter_chunks());assert .01<peak<1
        with wave.open(str(audio),'rb') as w:expected=w.readframes(w.getnframes())
        raw=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],stdout=subprocess.PIPE).stdout
        assert raw==expected==result.pcm.tobytes()
        progress=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],capture_output=True,text=True).stdout
        frames=int(re.findall(r'frame=(\d+)',progress)[-1]);assert frames==math.ceil(result.frames*12/24000)
        selected=(0,84,198,300,408,504,594,678,frames-1)
        select='+'.join(f'eq(n,{i})' for i in selected)
        proof=run(['ffmpeg','-v','info','-y','-i',str(movie),'-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',str(out/'proof-%02d.png')],capture_output=True,text=True)
        times=[float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',proof.stderr)]
        assert len(times)==len(selected) and all(abs(t-i/12)<.0001 for t,i in zip(times,selected))
        playback=out/'study-playback.mp4'
        run(['ffmpeg','-v','error','-y','-i',str(movie),'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(playback)])
        payload=run(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1'],stdout=subprocess.PIPE).stdout
        samples=np.frombuffer(payload,'<f4');assert np.isfinite(samples).all() and .01<np.max(abs(samples))<1
        assert abs(len(samples)/2/48000-result.frames/24000)<.05
        report=dict(command=command,wavSha256=result.wav_sha256,renderId=result.render_id,authoredSeconds=60,seconds=result.frames/24000,samples=result.frames,videoFrames=frames,decodedAudioSampleExact=True,masterPeak=peak,tailPeak=float(np.max(abs(last),initial=0)),aacPeak=float(np.max(abs(samples))),signalCount=len(result.signals),canvas=[result.layout.width,result.layout.height],proofTimes=times,interpretationIdentity=result.plan.interpretation_identity,interpretationTrace=[asdict(t) for t in result.plan.interpretation_trace])
        directory=result.signals.directory
    assert not directory.exists()
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(out/'verification.json')

if __name__=='__main__':main()
