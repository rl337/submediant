"""Original unmarked material under four modes; optional exact-audio video check."""
from pathlib import Path
import argparse,json,wave,subprocess,re,math
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding,PerformanceMode
from submediant.studio_video import VideoOptions


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-dir',type=Path,default=Path('build/performance-modes'));parser.add_argument('--video',action='store_true');args=parser.parse_args();out=args.output_dir;out.mkdir(parents=True,exist_ok=True)
    song=MusicalSong.load('examples/performance/performance-modes.song.json');definition=EquipmentStudioDefinition.load('studios/cello-room.equipment.json');binding=PerformanceBinding.load('examples/performance/grain-and-ember.binding.json');studio=EquipmentStudio(definition)
    records=[]
    with studio.session(song,binding).export(out/'default-normal.wav') as r:default_hash=r.wav_sha256
    for mode in PerformanceMode:
        wav=out/(mode.value+'.wav');movie=out/(mode.value+'.mp4') if args.video else None
        with studio.session(song,binding,performance_mode=mode).export(wav,movie,options=VideoOptions(fps=12,title=song.title+' / '+mode.value)) as r:
            record=dict(mode=mode.value,wavSha256=r.wav_sha256,renderId=r.render_id,samples=r.frames,seconds=r.frames/24000,trace=[dict(part=t.part,profile=t.profile,status=t.status,detail=t.detail) for t in r.plan.interpretation_trace])
            if mode is PerformanceMode.NORMAL:assert r.wav_sha256==default_hash,'Normal changed the default performance'
        if args.video:
            # The audio-only plan and video replan must resolve the same controls.
            with studio.session(song,binding,performance_mode=mode).export(out/(mode.value+'-audio-only.wav')) as audio:assert audio.wav_sha256==record['wavSha256']
            with wave.open(str(wav),'rb') as w:expected=w.readframes(w.getnframes())
            raw=subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],check=True,capture_output=True).stdout;assert raw==expected
            progress=subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],check=True,capture_output=True,text=True).stdout
            frames=int(re.findall(r'frame=(\d+)',progress)[-1]);assert frames==math.ceil(record['samples']*12/24000)
            record.update(decodedAudioSampleExact=True,audioOnlyVideoWavExact=True,videoFrames=frames)
            playback=out/(mode.value+'-playback.mp4')
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(movie),'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(playback)],check=True)
            import numpy as np
            payload=subprocess.run(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1'],check=True,capture_output=True).stdout;x=np.frombuffer(payload,'<f4');assert np.isfinite(x).all() and .01<np.max(abs(x))<1;assert abs(len(x)/2/48000-record['seconds'])<.05
            record['aacPeak']=float(np.max(abs(x)))
        records.append(record);print(mode.value,record['wavSha256'],flush=True)
    assert len({r['wavSha256'] for r in records})==4,'Built-in modes failed to produce distinct performances'
    (out/'verification.json').write_text(json.dumps(dict(description='Same original notes and techniques, no phrase annotations or explicit expression curves; automatic interpretation differs.',modes=records),indent=2)+'\n')

if __name__=='__main__':main()
