"""480p Cedar study: alternate native instrument and diagnostic views.

This is a visual derivative of the verified Cedar recording. The original native
face is cropped without scaling; plots read the matching retained mix. Its full
audio is preserved and five-second graph/room cards trail the natural decay.
"""
from pathlib import Path
from dataclasses import replace
import argparse,subprocess,math,json
import numpy as np
from pyiv import get_injector
from PIL import Image,ImageDraw,ImageFont
from submediant.observation_bundle import ObservationBundleConfig,ObservationBundleService
from submediant.observation_planning import ObservationPlanningOptions
from submediant.observation_views import RetainedEquipmentView
from submediant.component_model import SignalRef,require
from submediant.production_audio import file_hash
from submediant.static_plate_pcm import PlatePcmWave
from purpose_gallery_verification import invoke,verify_movie,verify_playback

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',type=Path,default=ROOT/'build/cedar-jazz-study');parser.add_argument('--output',type=Path,default=ROOT/'build/purpose-gallery/instrument');parser.add_argument('--ffmpeg',default=str(ROOT/'build/recording-tools/ffmpeg'));args=parser.parse_args()
    path=args.output;path.mkdir(parents=True,exist_ok=True);source=args.source;audio=source/'performance.wav';native=source/'performance.mp4';fps=12
    parent=json.loads((source/'recording.json').read_text())
    require(parent['model']=='accepted cedar-electric-guitar','Compact crop requires the qualified physical Cedar study')
    for relative,expected in parent['inputs'].items():require(file_hash(ROOT/relative)==expected,'Cedar study authored inputs changed')
    class Config(ObservationBundleConfig):
        def get_options(self):return replace(ObservationPlanningOptions(),max_records=12_000_000)
    with get_injector(Config()).inject(ObservationBundleService).open(source/'observations') as reader:
        view=RetainedEquipmentView.from_reader(reader,rate=24000);require(reader.fragments['mix'].audio_hash==file_hash(audio),'Cedar recording audio changed')
        with PlatePcmWave(audio) as wav:frames=wav.info['frames']
        count=math.ceil(frames*fps/24000);total=count+120
        # Verify all parent PCM and its video extent before using its native face.
        verify_movie(args.ffmpeg,native,audio,count,path)
        width,height=738,360;crop=[48,288,width,height]
        small=ImageFont.load_default(size=16);font=ImageFont.load_default(size=22)
        def base(title):
            image=Image.new('RGB',(854,480),'#10171d');draw=ImageDraw.Draw(image);draw.text((24,18),title,font=font,fill='#f1e6c9');return image,draw
        graph,d=base('CEDAR / recording path')
        names=[('Cedar guitar',32),('Clean amp',242),('Cardioid mic',452),('Stereo mix',662)]
        for label,x in names:
            d.rounded_rectangle((x,165,x+160,260),radius=8,outline='#d8e5df',width=2);d.text((x+10,185),label,font=small,fill='#d8e5df');d.text((x+10,220),'L / R' if 'Stereo' in label else 'out',font=small,fill='#9dbcc4')
        for x in (192,612):d.line((x,212,x+50,212),fill='#d8e5df',width=2)
        for x in range(402,452,9):d.line((x,212,min(x+3,452),212),fill='#d8e5df',width=2)
        d.text((32,310),'Solid: electrical audio. Dotted: acoustic propagation.',font=small,fill='#d8e5df');d.text((32,348),'One real capture feeds two independently named stereo buses.',font=small,fill='#9dbcc4');d.text((32,422),'Static context / full retained routing is included in the parent bundle.',font=small,fill='#9dbcc4');graph.save(path/'routing.png')
        room,d=base('CEDAR / padded booth and microphone')
        scene=reader.snapshot('capture-geometry')['scene'];require(scene['sizeM']==[2,2.4,2.4] and scene['sources'][0]['positionM']==[.7,.8,.65] and scene['microphones'][0]['positionM']==[.7,1.4,.65],'Compact room card requires the qualified Cedar booth placements');d.rectangle((48,85,298,385),outline='#d8e5df',width=2)
        for p,label,color in ((scene['sources'][0]['positionM'],'AMP','#ddbf78'),(scene['microphones'][0]['positionM'],'MIC','#90c8c1')):
            x=48+p[0]/2*250;y=85+p[1]/2.4*300;d.ellipse((x-6,y-6,x+6,y+6),fill=color);d.text((x+14,y-10),label,font=small,fill=color)
        d.line((135,260,135,225),fill='#90c8c1',width=2);d.text((48,400),'2.0 x 2.4 m / overhead',font=small,fill='#9dbcc4')
        rows=['Ceiling: 2.4 m','Source and capsule: z = 0.65 m','Cardioid front faces the amplifier','Walls / ceiling absorption: 0.70','Floor absorption: 0.40','Finite second-order reflections','Authored broadband approximation']
        for i,row in enumerate(rows):d.text((360,100+i*40),row,font=small,fill='#c2d5db')
        room.save(path/'room.png')
        movie=path/'study-lossless.mp4';pending=path/'.study-pending.mp4';log=path/'encoder.log'
        decoder=subprocess.Popen([args.ffmpeg,'-nostdin','-v','error','-i',str(native),'-map','0:v:0','-vf',f'crop={width}:{height}:48:288','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        with log.open('wb') as errors:
            encoder=subprocess.Popen([args.ffmpeg,'-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','854x480','-r','12','-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','alac','-movflags','+faststart',str(pending)],stdin=subprocess.PIPE,stderr=errors)
            try:
                for i in range(total):
                    if i>=count:image=graph if i<count+60 else room
                    else:
                        data=decoder.stdout.read(width*height*3);require(len(data)==width*height*3,'Native face video ended early');face=Image.frombytes('RGB',(width,height),data);sample=i*2000;end=min(frames,sample+2000)
                        image,d=base('Cedar Changes / instrument study')
                        signal=view.signals[SignalRef(('mix',),'left')];values=np.asarray(signal[max(0,end-2048):end],dtype=float)
                        if (i//60)%2==0:
                            image.paste(face,(58,60));d.text((24,432),'Native instrument / unscaled camera crop',font=small,fill='#b5d1d6')
                        else:
                            d.text((24,60),'STEREO MIX / left waveform and periodic-Hann spectrum',font=small,fill='#b5d1d6')
                            if len(values)>1:
                                peak=max(1e-8,float(np.max(np.abs(values))));groups=np.array_split(values,400)
                                for j,g in enumerate(groups):
                                    if len(g):d.line((26+j*2,170-float(g.max())/peak*72,26+j*2,170-float(g.min())/peak*72),fill='#9de1cd')
                                n=len(values);w=.5-.5*np.cos(2*np.pi*np.arange(n)/n);power=np.abs(np.fft.rfft(values*w))**2/(n*np.sum(w*w));power[1:-1 if n%2==0 else None]*=2
                                points=[(26+math.log(f/40)/math.log(300)*800,270-max(-100,min(0,10*math.log10(max(float(p),1e-20))))/100*135) for f,p in zip(np.fft.rfftfreq(n,1/24000),power) if f>=40]
                                if len(points)>1:d.line(points,fill='#b2c8e5',width=2)
                                d.text((26,246),f'+/-{peak:.4g} linear / rolling {len(values)/24:.1f} ms',font=small,fill='#b5d1d6')
                            d.text((26,413),'40 Hz',font=small,fill='#b5d1d6');d.text((26+math.log(1000/40)/math.log(300)*800-20,413),'1 kHz',font=small,fill='#b5d1d6');d.text((760,413),'12 kHz',font=small,fill='#b5d1d6');d.text((300,435),'Power / bin: -100 to 0 dB',font=small,fill='#b5d1d6')
                        d.text((24,458),'Alternating views / graph and room follow full decay',font=small,fill='#9dbcc4');d.text((738,458),f'{sample/24000:05.2f} s',font=small,fill='#9dbcc4')
                    if i in (0,90,count-1,count,count+60,total-1):image.save(path/f'proof-{i:05d}.png')
                    encoder.stdin.write(image.tobytes())
                require(not decoder.stdout.read(1),'Native face video has unexpected extra frames');require(decoder.wait(timeout=30)==0,'Native face decoding failed')
                encoder.stdin.close();require(encoder.wait(timeout=600)==0,'Compact encoder failed')
            finally:
                for process in (decoder,encoder):
                    if process.poll() is None:process.kill();process.wait()
                decoder.stdout.close()
        checks=verify_movie(args.ffmpeg,pending,audio,total,path,tuple((n,path/f'proof-{n:05d}.png') for n in (count,count+60,total-1)));pending.replace(movie)
        playback=path/'study-playback.mp4';invoke(args.ffmpeg,['-y','-i',movie,'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-movflags','+faststart',playback]);preview=verify_playback(args.ffmpeg,playback,audio,path,movie)
        report=dict(status='passed',purpose='Single instrument experiment',participants=1,size=[854,480],fps=12,audioFrames=frames,audioRate=24000,videoFrames=total,outroSeconds=10,tailPreserved=True,releaseCoverageQualified=False,
                    zeroAudioExecutions=True,verification=checks,playbackVerification=preview,output=playback.name,lossless=movie.name,nativeVideoSha256=file_hash(native),nativeCrop=crop,
                    sourceAudio=str(audio.resolve()),sourceAudioSha256=file_hash(audio),sourceFragment=reader.fragments['source'].identity,mixFragment=reader.fragments['mix'].identity,
                    temporalViews=['native instrument face','output signal analysis'],focusPeriodSeconds=5,contextGeometry=scene,losslessSha256=file_hash(movie),playbackSha256=file_hash(playback))
        (path/'study.json').write_text(json.dumps(report,indent=2)+'\n');print('RENDERED compact Cedar',total,'frames')


if __name__=='__main__':main()
