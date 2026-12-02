"""Render the authored Cedar jazz study once, then append retained context plates.

Uses the accepted physical Cedar model unchanged. A focused board reuses the
existing guitar hardware painter at native size and actual string/output signals.
All harmony, pitches, timings and velocities are authored JSON, not renderer rules.
"""
from dataclasses import dataclass,replace,asdict
from pathlib import Path
from hashlib import sha256
import argparse,json,math,os,subprocess,sys,wave
import numpy as np
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef,require,identity
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.equipment_studio import EquipmentStudioConfig
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.observation_planning import ObservationPlanningOptions
from submediant.observation_plan_model import ProductionPreset
from submediant.performance_video import PerformanceBoardFactory
from submediant.equipment_skins import EquipmentSkinFactory
from submediant.tabletop_board import TabletopBoardFactory
from submediant.studio_video import VideoOptions
from submediant.static_plate_tools import PlateVideoEncoder,PlateEncoderOptions
from submediant.production_audio import file_hash
from submediant.static_plate_pcm import PlatePcmWave
from submediant.static_plate_export import _pcm_digest

ROOT=Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class StudyDisplay:
    instrument: str
    harmony_json: str
    @property
    def harmony(self):return json.loads(self.harmony_json)


class StudyEncoder(PlateVideoEncoder):
    def start(self,command,*,stdin,stderr):return super().start([self.options.executable,*command[1:]],stdin=stdin,stderr=stderr)


class FocusedBoard:
    """A camera crop, not a scaled board; diagnostics read actual native samples."""
    def __init__(self,parent,result,display,title):
        from PIL import Image,ImageDraw,ImageFont
        self.parent,self.result,self.display=parent,result,display;self.harmony=display.harmony
        self.target=display.instrument;self.base=Image.new('RGB',(1920,1080),'#10171d');draw=ImageDraw.Draw(self.base)
        self.font=ImageFont.load_default(size=20);self.small=ImageFont.load_default(size=17);self.heading=ImageFont.load_default(size=32)
        pose=next(p for p in result.layout.poses if p.key==self.target);x,y,w,h=pose.bounds
        self.crop=(max(0,int(x)-20),max(0,int(y)-20),min(parent.base.width,math.ceil(x+w)+20),min(parent.base.height,math.ceil(y+h)+20))
        require(self.crop[2]-self.crop[0]<=900 and self.crop[3]-self.crop[1]<=440,'Native instrument face cannot fit this focused study')
        self.notes=next(p.notes for p in result.plan.devices if p.definition.id==self.target)
        draw.text((48,36),title,font=self.heading,fill='#f1e6c9')
        draw.text((48,88),f"Physical Cedar / {self.harmony['tempoBpm']} BPM / swung eighths / one instrument",font=self.font,fill='#bbc8ce')
        draw.text((48,254),'INSTRUMENT / native hardware face and real string observations',font=self.small,fill='#a8bac4')
        draw.text((1040,282),'GUITAR OUTPUT / actual waveform',font=self.font,fill='#d9e8e5')
        draw.text((1040,607),'GUITAR OUTPUT / periodic Hann power spectrum',font=self.font,fill='#d9e8e5')
        draw.text((48,727),'STRING DRIVE / RMS and peak over this video interval',font=self.small,fill='#b4c9ce')
        draw.text((1040,928),'Pre-electrical string meters; post-electrical guitar plots.',font=self.small,fill='#b4c9ce')
        draw.text((1040,958),'Recording: clean amp / cardioid mic / padded booth.',font=self.small,fill='#b4c9ce')
        draw.text((48,1040),'Audio graph and microphone positions follow the complete natural decay.',font=self.small,fill='#9caeb7')
        self.last_metadata=dict(instrument=self.target,crop=list(self.crop),size=[1920,1080],representation='native equipment face with actual signal diagnostics',
            stringSignals=[dict(path=[self.target],port='string-'+str(i)) for i in range(1,7)],plotSignal=dict(path=[self.target],port='out'),diagramId=result.layout.diagram_identity)
    def samples(self,port,start,stop):
        signal=self.result.signals[SignalRef((self.target,),port)]
        if start>=len(signal):return np.zeros(0)
        return np.asarray(signal[start:min(stop,len(signal))],dtype=float)
    def frame(self,index,fps):
        from PIL import ImageDraw
        image=self.base.copy();draw=ImageDraw.Draw(image);left=index*24000//fps;right=min(self.result.frames,(index+1)*24000//fps)
        image.paste(self.parent.frame(index,fps).crop(self.crop),(48,288))
        for i,bar in enumerate(self.harmony['bars']):
            x=48+(i%8)*228;y=134+(i//8)*50;active=bar['startFrame']<=left<bar['stopFrame']
            draw.rounded_rectangle((x,y,x+214,y+40),radius=5,fill='#345f69' if active else '#1b2932',outline='#5c747e' if active else '#263943')
            draw.text((x+12,y+8),f"{bar['number']:02d}  {bar['chord']}",font=self.font,fill='#ffffff' if active else '#a5b8c2')
        names=('E2','A2','D3','G3','B3','E4')
        for i,name in enumerate(names,1):
            y=766+(i-1)*39;values=self.samples('string-'+str(i),left,right)
            rms=float(np.sqrt(np.mean(values*values))) if len(values) else 0.;peak=float(np.max(np.abs(values))) if len(values) else 0.
            active=[n for n in self.notes if n.voice=='string-'+str(i) and n.start_frame<=left<n.end_frame]
            label=' / '.join(str(n.pitch) for n in active) or 'rest'
            draw.text((48,y),f'{i} / {name}   score MIDI {label}',font=self.small,fill='#d7e1e5')
            draw.rectangle((340,y+4,720,y+21),fill='#1b2931');width=380*max(0,min(1,(20*math.log10(max(rms,1e-12))+60)/60))
            if width:draw.rectangle((340,y+4,340+width,y+21),fill='#6caf9e')
            draw.text((742,y),f'{20*math.log10(max(peak,1e-12)):5.1f} dB',font=self.small,fill='#b7d7ce')
        samples=self.samples('out',max(0,right-2048),right)
        x,y,w,h=1040,330,820,210;draw.rectangle((x,y,x+w,y+h),outline='#425a66')
        if len(samples):
            peak=max(1e-6,float(np.max(np.abs(samples))));groups=np.array_split(samples,min(410,len(samples)))
            for i,g in enumerate(groups):
                px=x+(i+.5)*w/len(groups);draw.line((px,y+h/2-float(g.max())/peak*h*.45,px,y+h/2-float(g.min())/peak*h*.45),fill='#9de1cd')
            draw.text((x,y+h+12),f'±{peak:.4g} linear amplitude / rolling {len(samples)/24:.1f} ms',font=self.small,fill='#afc4cd')
        x,y,w,h=1040,652,820,210;draw.rectangle((x,y,x+w,y+h),outline='#425a66')
        if len(samples)>=2:
            n=len(samples);window=.5-.5*np.cos(2*np.pi*np.arange(n)/n);power=np.abs(np.fft.rfft(samples*window))**2/(n*np.sum(window*window));power[1:-1 if n%2==0 else None]*=2
            frequencies=np.fft.rfftfreq(n,1/24000);points=[]
            for frequency,value in zip(frequencies,power):
                if frequency<40:continue
                px=x+math.log(frequency/40)/math.log(12000/40)*w;db=max(-100,min(0,10*math.log10(max(float(value),1e-20))))
                points.append((px,y-db/100*h))
            if len(points)>1:draw.line(points,fill='#c0d5e6',width=2)
        draw.text((x,y+h+12),'40 Hz',font=self.small,fill='#9fb4bf');draw.text((x+math.log(1000/40)/math.log(12000/40)*w-20,y+h+12),'1 kHz',font=self.small,fill='#9fb4bf');draw.text((x+w-70,y+h+12),'12 kHz',font=self.small,fill='#9fb4bf')
        draw.text((x+w-142,y+6),'0 to -100 dB',font=self.small,fill='#9fb4bf')
        state='natural decay' if left>=self.harmony['bars'][-1]['stopFrame'] else 'performance'
        draw.text((1440,1040),f'{left/24000:05.2f} s / {state}',font=self.small,fill='#a9c0c7')
        return image


class FocusedBoardFactory(PerformanceBoardFactory):
    def __init__(self,skins: EquipmentSkinFactory,tabletop: TabletopBoardFactory,display: StudyDisplay):super().__init__(skins,tabletop);self.display=display
    def create(self,result,title,studio,cover,skin):return FocusedBoard(super().create(result,title,studio,cover,skin),result,self.display,title)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'build/cedar-jazz-study');parser.add_argument('--ffmpeg',default=str(ROOT/'build/recording-tools/ffmpeg'));args=parser.parse_args()
    output=args.output.resolve();output.mkdir(parents=True);assets=ROOT/'examples/performance/cedar-jazz';harmony=(assets/'harmony.json').read_text()
    class StudioConfig(EquipmentStudioConfig):
        def get_video_encoder_class(self):return StudyEncoder
        def get_board_factory_class(self):return FocusedBoardFactory
        def configure(self):
            super().configure();self.register_instance(PlateEncoderOptions,PlateEncoderOptions(args.ffmpeg));self.register_instance(StudyDisplay,StudyDisplay('guitar',harmony))
    class RecordingConfig(EquipmentObservationConfig):
        def get_options(self):return replace(ObservationPlanningOptions(),max_records=12_000_000)
    scene=RoomScene.load(ROOT/'studios/rooms/padded-booth.room.json');studio=RoomCaptureConfig().compile(EquipmentStudioDefinition.load(assets/'studio.json'),scene)
    session=EquipmentStudio(studio,StudioConfig).session(MusicalSong.load(assets/'song.json'),PerformanceBinding.load(assets/'binding.json'))
    recorder=get_injector(RecordingConfig()).inject(EquipmentObservationRecorder);prepared=recorder.prepare(session,scene,preset=ProductionPreset.INSTRUMENT)
    plan=recorder.record(session,prepared,output/'observations',output/'performance.wav',video=output/'performance.mp4',video_options=VideoOptions(fps=12,title=session.song.title))
    (output/'recording.json').write_text(json.dumps(dict(title=session.song.title,scoreSeconds=30,tempoBpm=128,notes=len(session.song.parts[0].notes),model='accepted cedar-electric-guitar',observationCosts=asdict(plan.costs),inputs={str(p.relative_to(ROOT)):file_hash(p) for p in (assets/'song.json',assets/'studio.json',assets/'binding.json',assets/'harmony.json',ROOT/'studios/rooms/padded-booth.room.json')}),indent=2))
    print('Recorded accepted physical Cedar once:',output,flush=True)
    # Continue in a fresh process: retention and video publication already complete.
    subprocess.run([sys.executable,__file__,'--finish',str(output),'--ffmpeg',args.ffmpeg],check=True)


def finish():
    # Independent reader supplies only higher bounded record count for this declared profile.
    parser=argparse.ArgumentParser();parser.add_argument('--finish',type=Path);parser.add_argument('--ffmpeg');args=parser.parse_args();output=args.finish
    from submediant.observation_bundle import ObservationBundleConfig
    from submediant.static_plate_pcm import PlatePcmWave
    # Build context through the normal static-plate proof, which also traps DSP.
    context=output/'context-recording-path'
    if not (context/'presentation.json').exists():
        subprocess.run([sys.executable,str(ROOT/'scripts/check_static_plates.py'),'--bundle',str(output/'observations'),'--audio',str(output/'performance.wav'),'--output',str(context),'--max-records','12000000','--connected-ports-only','--ffmpeg',args.ffmpeg],check=True,stdout=subprocess.DEVNULL)
    info=json.loads((context/'presentation.json').read_text());base=info['timeline']['performanceVideoFrames'];total=base+120
    require(info['selectedAudio']['sourceSha256']==file_hash(output/'performance.wav') and info['timeline']['outroVideoFrames']==120,'Existing context belongs to another recording or schedule')
    require(file_hash(context/info['video'])==info['videoSha256'],'Existing context video changed')
    for plate in info['plates'].values():require(file_hash(context/plate['png'])==plate['pngSha256'],'Existing context plate changed')
    movie=output/'cedar-changes-lossless.mp4'
    from PIL import Image,ImageDraw,ImageFont
    legends=Image.new('RGBA',(1920,1080),(0,0,0,0));draw=ImageDraw.Draw(legends);font=ImageFont.load_default(size=17);bg='#10171d';fg='#9fb4bf'
    draw.rectangle((1040,874,1865,904),fill=bg)
    for x,label in ((1040,'40 Hz'),(1040+math.log(1000/40)/math.log(12000/40)*820-20,'1 kHz'),(1790,'12 kHz')):draw.text((x,874),label,font=font,fill=fg)
    draw.rectangle((48,766,338,1005),fill=bg)
    for i,name in enumerate(('E2','A2','D3','G3','B3','E4')):draw.text((48,766+i*39),f'{i+1} / {name}',font=font,fill='#d7e1e5')
    overlay=output/'study-legends.png';legends.save(overlay)
    filters=f'[0:v][2:v]overlay=0:0:shortest=1[study];[1:v]trim=start_frame={base},setpts=PTS-STARTPTS[outro];[study][outro]concat=n=2:v=1:a=0[v]'
    subprocess.run([args.ffmpeg,'-nostdin','-v','error','-y','-i',str(output/'performance.mp4'),'-i',str(context/'presentation.mp4'),'-loop','1','-framerate','12','-i',str(overlay),'-filter_complex',filters,'-map','[v]','-map','0:a:0','-map_metadata','1','-map_chapters','1','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(movie)],check=True)
    decoded=output/'decoded.wav';subprocess.run([args.ffmpeg,'-nostdin','-v','error','-y','-i',str(movie),'-map','0:a:0','-c:a','pcm_s16le',str(decoded)],check=True)
    with PlatePcmWave(output/'performance.wav') as source,PlatePcmWave(decoded) as delivery:require(source.info==delivery.info,'Final audio extent changed')
    require(_pcm_digest(decoded)==_pcm_digest(output/'performance.wav'),'Final audio differs from recorded PCM');decoded.unlink()
    checks=output/'final-checks';checks.mkdir(exist_ok=True);select="select='"+'+'.join(f'eq(n,{i})' for i in (0,base-1,base,base+59,base+60,total-1))+"'"
    subprocess.run([args.ffmpeg,'-nostdin','-v','error','-y','-i',str(movie),'-vf',select,'-fps_mode','passthrough',str(checks/'frame-%03d.png')],check=True)
    from PIL import ImageChops,ImageStat
    cut_errors=[]
    for number,plate in ((3,'routing'),(4,'routing'),(5,'room'),(6,'room')):
        with Image.open(checks/f'frame-{number:03d}.png') as decoded,Image.open(context/info['plates'][plate]['png']) as expected:
            stats=ImageStat.Stat(ImageChops.difference(decoded.convert('RGB'),expected.convert('RGB')));error=(sum(v*v for v in stats.rms)/3)**.5
            require(error<8,'Final context cut image differs from this recording');cut_errors.append(error)
    frame_md5=output/'final-frames.md5';subprocess.run([args.ffmpeg,'-nostdin','-v','error','-y','-i',str(movie),'-map','0:v:0','-f','framemd5',str(frame_md5)],check=True)
    require(sum(1 for row in frame_md5.read_text().splitlines() if row and not row.startswith('#'))==total,'Final movie frame count changed')
    playback=output/'cedar-changes-playback.mp4';subprocess.run([args.ffmpeg,'-nostdin','-v','error','-y','-i',str(movie),'-map','0:v:0','-map','0:a:0','-map_metadata','0','-map_chapters','0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-movflags','+faststart',str(playback)],check=True)
    aac=output/'decoded-playback.wav';subprocess.run([args.ffmpeg,'-nostdin','-v','error','-y','-i',str(playback),'-map','0:a:0','-c:a','pcm_s16le',str(aac)],check=True)
    with PlatePcmWave(aac) as stream:
        rate=stream.info['rate'];channels=stream.info['channels'];count=stream.info['frames'];peak=0.;power=0.;samples=0
        while True:
            block=stream.readframes(4096)
            if not block:break
            values=np.frombuffer(block,dtype='<i2').astype(float)/32768;peak=max(peak,float(np.max(np.abs(values))));power+=float(np.sum(values*values));samples+=len(values)
    aac.unlink();require(rate==24000 and channels==2 and abs(count-info['selectedAudio']['frames'])<=1024 and peak>1e-5 and peak<.99,'AAC preview clock/levels/extent are invalid')
    report=dict(status='passed',scoreSeconds=30,recordedAudioSeconds=info['selectedAudio']['frames']/info['selectedAudio']['rate'],videoSeconds=total/12,videoFrames=total,
                originalPcmPreserved=True,finalContextCutRmsErrors=cut_errors,playbackCodec='AAC-LC',playbackPeak=peak,playbackRms=(power/samples)**.5,outroSeconds=10,audioWav='performance.wav',losslessVideo=movie.name,playbackDerivative=playback.name,
                recording=info['selectedAudio'],contextDirectory=context.name,harmony='examples/performance/cedar-jazz/harmony.json',sourceHashesUnchanged=info['selectedAudio']['sourceSha256']==file_hash(output/'performance.wav'))
    (output/'study.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))


if __name__=='__main__':
    if '--finish' in sys.argv:finish()
    else:main()
