"""Render and verify an explicit expressive variant, including full-song video."""
from pathlib import Path
from hashlib import sha256
import argparse,json,subprocess,sys,shutil,wave,math,re
import numpy as np
from submediant.timeline_directions import TimelineDirections
from submediant.output_paths import check_output_paths

def run(cmd,**kw):return subprocess.run(cmd,check=True,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',type=Path);p.add_argument('directions',type=Path);p.add_argument('output_dir',type=Path);p.add_argument('--fps',type=int,default=12);p.add_argument('--reuse',action='store_true');a=p.parse_args()
    source=a.sequence.resolve();out=a.output_dir.resolve();paths=[source,a.directions.resolve(),*[source.with_name(n) for n in ('full-video.json','cover.png') if source.with_name(n).is_file()]]
    before={str(p):sha256(p.read_bytes()).hexdigest() for p in paths};derived=out/'sequence.json';audio=out/'song.wav';movie=out/'song.mp4';playback=out/'song-playback.mp4'
    check_output_paths(paths,[derived,audio,movie,playback,out/'full-video.json',out/'cover.png',out/'verification.json',out/'sequence.interpretation.json'])
    out.mkdir(parents=True,exist_ok=True);directions=TimelineDirections.load(a.directions)
    if not a.reuse:
        run([sys.executable,str(Path(__file__).with_name('apply_timeline_directions.py')),str(source),str(a.directions),str(derived)])
        for name in ('full-video.json','cover.png'):
            if source.with_name(name).is_file():shutil.copyfile(source.with_name(name),out/name)
        if (out/'full-video.json').exists():
            video=json.loads((out/'full-video.json').read_text());labels={p.direction.start:p.direction.profile.value.split('-')[0].upper() for p in directions.phrases}
            for chapter in video['chapters']:
                if chapter['frame'] in labels:chapter['name']=labels[chapter['frame']]+' / '+chapter['name']
            (out/'full-video.json').write_text(json.dumps(video,indent=2)+'\n')
        command=[sys.executable,'-m','submediant','audio',str(derived),str(audio),'--video',str(movie),'--fps',str(a.fps)]
        run(command)
    data=json.loads(derived.read_text());source_data=json.loads(source.read_text())
    assert data['assets']==source_data['assets'] and data['roomRecipe']==source_data['roomRecipe']
    for x,y in zip(source_data['events'],data['events']):
        x=dict(x);y=dict(y);x.pop('gain');y.pop('gain');assert x==y
    with wave.open(str(audio),'rb') as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(24000,1,2);frames=w.getnframes();pcm=w.readframes(frames)
    assert frames==data['outputFrames'] and sha256(audio.read_bytes()).hexdigest()==data['expectedWavSha256']
    decoded=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1'],stdout=subprocess.PIPE).stdout;assert decoded==pcm
    progress=run(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],capture_output=True,text=True).stdout
    video_frames=int(re.findall(r'frame=(\d+)',progress)[-1]);assert video_frames==math.ceil(frames*a.fps/24000)
    if not a.reuse:run(['ffmpeg','-v','error','-y','-i',str(movie),'-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(playback)])
    raw=run(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1'],stdout=subprocess.PIPE).stdout;floats=np.frombuffer(raw,'<f4');assert np.isfinite(floats).all() and .001<np.max(abs(floats))<1;assert abs(len(floats)/96000-frames/24000)<.05
    selected=[0,60*a.fps,120*a.fps,video_frames-1];select='+'.join(f'eq(n,{i})' for i in selected)
    proof=run(['ffmpeg','-v','info','-y','-i',str(movie),'-vf',f"select='{select}',showinfo",'-fps_mode','passthrough',str(out/'proof-%02d.png')],capture_output=True,text=True)
    times=[float(v) for v in re.findall(r'\bn:\s*\d+.*?pts_time:([\d.]+)',proof.stderr)];assert len(times)==len(selected) and all(abs(t-i/a.fps)<.0001 for t,i in zip(times,selected))
    assert before=={str(p):sha256(p.read_bytes()).hexdigest() for p in paths}
    report=dict(wavSha256=data['expectedWavSha256'],sourceWavSha256=source_data['expectedWavSha256'],sourceFiles=before,samples=frames,seconds=frames/24000,videoFrames=video_frames,fps=a.fps,decodedAudioSampleExact=True,masterPeak=float(np.max(abs(np.frombuffer(pcm,'<i2').astype(float))))/32768,aacPeak=float(np.max(abs(floats))),proofTimes=times,assetsPitchesTimingUnchanged=True,interpretation=json.loads((out/'sequence.interpretation.json').read_text()))
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(out/'verification.json')
if __name__=='__main__':main()
