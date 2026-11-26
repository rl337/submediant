"""Author and verify an original strumming, fingerpicking and solo uke study."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import sys
import numpy as np
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import require,SignalRef
from submediant.phrase_directions import BeatClock,PerformanceMode

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'examples/performance/lanterns-ukulele'
OUTPUT=ROOT/'build/ukulele-performance'
TUNING=(67,60,64,69)
CHORDS={'C':(0,0,0,3),'Am':(2,0,0,0),'F':(2,0,1,0),'G7':(0,2,1,2),'D7':(2,2,2,3)}


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def prepare():
    clock=BeatClock(96);notes=[];strums=[]
    progression=('C','Am','F','G7','C','F','D7','G7','C','Am','F','G7','C','F','G7','C')
    def note(beat,duration,string,pitch,velocity):
        notes.append(dict(id=f'n{len(notes)}',startFrame=clock.frame(beat),durationFrames=clock.frame(beat+duration)-clock.frame(beat),
            pitch=pitch,velocity=velocity,voice=f'string-{string}'))
    def strum(beat,duration,chord,direction,strings=(1,2,3,4),velocity=.65):
        strums.append(dict(id=f's{len(strums)}',startFrame=clock.frame(beat),durationFrames=clock.frame(beat+duration)-clock.frame(beat),
            velocity=velocity,direction=direction,spreadFrames=720 if direction=='down' else 480,
            strings=[dict(voice=f'string-{i}',pitch=TUNING[i-1]+chord[i-1]) for i in strings]))
    melody=((72,76,79,76,74,72,71,72),(72,76,81,79,76,72,71,69),
            (69,72,77,76,74,72,69,72),(71,74,79,77,76,74,71,72))
    for bar,chord_name in enumerate(progression):
        chord=CHORDS[chord_name];start=bar*4
        if bar<4:
            for i,string in enumerate((2,3,1,4,2,3,1,4)):
                beat=i*.5;note(start+beat,min(1.25,4-beat),string,TUNING[string-1]+chord[string-1],.58 if string==2 else .48)
        elif bar<8:
            for beat,direction,duration in ((0,'down',1.2),(1.5,'down',.4),(2,'up',.4),(2.5,'down',.7),(3.5,'up',.45)):
                strum(start+beat,duration,chord,direction,velocity=.68 if direction=='down' else .48)
        elif bar<12:
            for beat in (0,2):note(start+beat,1.65,2,TUNING[1]+chord[1],.42)
            for i,pitch in enumerate(melody[bar-8]):note(start+i*.5,.45,4,pitch,.7 if i%2==0 else .6)
        else:
            for beat,direction,duration in ((0,'down',1.2),(1.5,'up',.6),(2.5,'down',1.3)):
                strum(start+beat,duration,chord,direction,(1,2,3),.55)
            pitches=(72,76,79,72) if bar==15 else tuple(melody[(bar-12)%4][i] for i in (0,2,4,6))
            for i,pitch in enumerate(pitches):note(start+i,.9,4,pitch,.7)
    song=dict(format='submediant.performance',version=1,title='Lanterns by the Shore - ukulele study',sampleRate=24000,
        tempoBpm=96,durationFrames=clock.frame(64),parts=[dict(id='uke',family='string',notes=notes,strums=strums)],
        phrases=[dict(id='tentative-verse',profile='awkward-v1',startBeat=24,endBeat=28,parts=['uke'],intensity=.85,rampBeats=.5),
                 dict(id='confident-reprise',profile='goat-v1',startBeat=48,endBeat=64,parts=['uke'],intensity=.85,rampBeats=1)])
    MusicalSong.from_dict(song)
    write(SOURCE/'song.json',song)
    write(SOURCE/'binding.json',dict(format='submediant.binding',version=1,assignments=[dict(part='uke',device='uke')]))
    for body in ('warm','bright'):
        studio=dict(format='submediant.equipment-studio',version=1,id=f'lanterns-{body}',layoutStyle='compound',
            devices=[dict(id='uke',label='UKULELE / HIGH G',kind='ukulele',level=1,body=body,showComponents=False),
                dict(id='mix',label='Master',kind='mixer',gain=1)],
            connections=[dict(source=['uke','out'],target=['mix','in'],gain=1)],master=['mix','out'])
        EquipmentStudioDefinition.from_dict(studio);write(SOURCE/f'{body}.equipment.json',studio)
    write(SOURCE/'sections.json',dict(authorship='Original study authored for Submediant; no borrowed melody or recording.',
        style='Relaxed Hawaiian-inspired major-key vamp; not a traditional or culturally authenticated arrangement.',
        sections=[dict(name=name,startBeat=start,endBeat=end) for name,start,end in
            (('Fingerpicked opening',0,16),('Up/down strummed verse',16,32),('Fretted solo with bass notes',32,48),('Melody and three-string strum reprise',48,64))],
        chords=progression,tuningOrder='Physical string order: G4 C4 E4 A4',
        playability='No conflicting simultaneous frets on one string; full hand/finger reach is not mechanically validated.'))
    print(SOURCE)


def render(video=False):
    from submediant.studio_video import VideoOptions
    from scripts.xylophone_equipment_study import verify_video
    from submediant.spectral_energy import BandAnalysisConfig,BandEnergyAnalyzer
    from submediant.mallet_transfer_study import MalletTransferConfig,TransferFeatures
    OUTPUT.mkdir(parents=True,exist_ok=True)
    song=MusicalSong.load(SOURCE/'song.json');binding=PerformanceBinding.load(SOURCE/'binding.json')
    analyzer=get_injector(BandAnalysisConfig()).inject(BandEnergyAnalyzer)
    features=get_injector(MalletTransferConfig()).inject(TransferFeatures)
    records=[];string_pins=None
    for body,mode in (('warm',PerformanceMode.NORMAL),('bright',PerformanceMode.NORMAL),('warm',PerformanceMode.NON_EXPRESSIVE)):
        label=body if mode is PerformanceMode.NORMAL else 'neutral'
        definition=EquipmentStudioDefinition.load(SOURCE/f'{body}.equipment.json')
        session=EquipmentStudio(definition).session(song,binding,performance_mode=mode)
        wav=OUTPUT/f'{label}.wav';movie=OUTPUT/f'{label}.mp4'
        with session.export(wav,movie if video and label=='warm' else None,options=VideoOptions(fps=12)) as result:
            samples=result.signals[SignalRef(('mix',),'out')][:]
            record=dict(label=label,wavSha256=result.wav_sha256,renderId=result.render_id,frames=result.frames,
                peak=float(np.max(abs(samples))),rms=float(np.sqrt(np.mean(samples*samples))),layout=[result.layout.width,result.layout.height],
                absoluteBandShare=analyzer.analyze_samples(samples,sample_rate=24000).composition_share.tolist(),strings=[])
            pins=[]
            for i in range(1,5):
                values=result.signals[SignalRef(('uke','strings'),f'string-{i}')][:]
                pins.append(sha256(values.astype('<f8').tobytes()).hexdigest())
                note=next(n for n in song.parts[0].notes if n.voice==f'string-{i}')
                measured=features.measure(values[note.start_frame:note.start_frame+12000],440*2**((note.pitch-69)/12))
                record['strings'].append(dict(voice=note.voice,firstPitch=note.pitch,absoluteShare=measured.absolute_share.tolist(),
                    relativeShare=measured.relative_share.tolist(),relativeCoverage=measured.coverage))
            if label=='warm':string_pins=pins
            if label=='bright':require(pins==string_pins,'Changing body altered string excitation')
        if video and label=='warm':
            record.update(verify_video(wav,movie,record['frames']))
            cli=OUTPUT/'cli.wav'
            subprocess.run([sys.executable,'-m','submediant','audio',str(SOURCE/'song.json'),str(cli),
                '--studio',str(SOURCE/'warm.equipment.json'),'--binding',str(SOURCE/'binding.json')],
                check=True,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))
            require(cli.read_bytes()==wav.read_bytes(),'CLI and video WAV differ');record['cliExact']=True
        records.append(record);print(json.dumps({k:v for k,v in record.items() if k not in ('strings','absoluteBandShare')}),flush=True)
    require(len({r['wavSha256'] for r in records})==3,'Body and expression comparisons must differ')
    write(OUTPUT/('video-verification.json' if video else 'verification.json'),dict(records=records,
        featureMethod=dict(absolute=analyzer.options.method(),relativeCenters=features.options.relative_centers,
            relativeRange=[.5,5],coverageOrder=['inside','below','above'],relativeWindow='First 0.5 seconds of each isolated pre-body string stem'),
        qualification='Authored effective model; no recording fit or acoustic authenticity claim. Body variants and expression compared with identical master gain.'))


def run(action,ffmpeg=None):
    if action=='prepare':prepare()
    elif action=='check':render()
    elif action=='video':
        from scripts.xylophone_equipment_study import encoder_path
        with encoder_path(ffmpeg):render(True)
    elif action=='proofs':
        from scripts.xylophone_equipment_study import encoder_path
        require((OUTPUT/'warm.mp4').is_file(),'Render the performance video first')
        with encoder_path(ffmpeg):
            for second in (5,15,25,35,40):
                path=OUTPUT/f'warm-section-{second}s.png'
                subprocess.run(['ffmpeg','-v','error','-y','-ss',str(second),'-i',str(OUTPUT/'warm.mp4'),'-frames:v','1',str(path)],check=True)
                print(path)
    else:raise ValueError('Unknown ukulele performance action')
