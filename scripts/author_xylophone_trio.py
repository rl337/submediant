"""Author an original sixteen-second native-equipment demonstration."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def author():
    out=ROOT/'examples/performance/xylophone-trio';out.mkdir(parents=True,exist_ok=True)
    def save(name,value):(out/name).write_text(json.dumps(value,indent=2)+'\n')
    xylo=[];bass=[];drums=[]
    figures=((65,69,72,74,72,69,67,65),(70,74,77,81,77,74,72,70),
             (72,76,79,83,81,79,76,72),(65,69,72,77,76,72,69,65))
    def note(id_,beat,pitch,velocity,voice,duration=.25):
        return dict(id=id_,startFrame=round(beat*12000),durationFrames=round(duration*12000),pitch=pitch,velocity=velocity,voice=voice)
    for bar in range(8):
        figure=figures[bar%4]
        for i,pitch in enumerate(figure):
            xylo.append(note(f'x-{bar}-{i}',bar*4+i*.5,pitch,.8 if i%2==0 else .65,f'bar-{pitch}',.35))
        root=(41,46,48,41)[bar%4]
        for beat in range(4):
            bass.append(note(f'b-{bar}-{beat}',bar*4+beat,root+(7 if beat==2 else 0),.58,'string-2',.8))
            drums.append(note(f'k-{bar}-{beat}',bar*4+beat,36 if beat%2==0 else 38,.65 if beat%2==0 else .45,'kick' if beat%2==0 else 'snare',.2))
            for off in (0,.5):
                drums.append(note(f'h-{bar}-{beat}-{int(off*2)}',bar*4+beat+off,42,.3,'hat',.12))
    # Explicit short alternating roll and closing dyad; tags never insert notes.
    xylo=[n for n in xylo if n['startFrame']<30*12000]
    for i in range(8):
        pitch=72 if i%2==0 else 77
        xylo.append(note(f'roll-{i}',30+i*.125,pitch,.65+.025*i,f'bar-{pitch}',.1))
    for pitch in (65,77):xylo.append(note(f'last-{pitch}',31,pitch,.85,f'bar-{pitch}',.5))
    save('song.json',dict(format='submediant.performance',version=1,title='Wood, Wire and Time',sampleRate=24000,
        durationFrames=384000,tempoBpm=120,parts=[dict(id='mallets',family='percussion',notes=xylo),
        dict(id='bass',family='string',notes=bass),dict(id='drums',family='percussion',notes=drums)],
        phrases=[dict(id='tentative',profile='awkward-v1',startBeat=8,endBeat=16,parts=['mallets'],intensity=1,rampBeats=.5),
                 dict(id='confident',profile='goat-v1',startBeat=16,endBeat=32,parts=['mallets'],intensity=1,rampBeats=.5)]))
    save('binding.json',dict(format='submediant.binding',version=1,assignments=[dict(part=p,device=d) for p,d in
        (('mallets','xylo'),('bass','bass'),('drums','kit'))]))
    for mallet in ('hardrubber','rosewood'):
        save(f'{mallet}.equipment.json',dict(format='submediant.equipment-studio',version=1,id=f'xylophone-trio-{mallet}',
            layoutStyle='compound',devices=[dict(id='xylo',label='XYLOPHONE / '+mallet.upper(),kind='xylophone',level=1,mallet=mallet,showComponents=False),
            dict(id='bass',label='Solid wood bass',kind='solid-wood-bass',showComponents=False,stringLeds=True),
            dict(id='kit',label='Pocket drums',kind='pocket-drum-kit',level=.18),
            dict(id='console',label='Trio console',kind='channel-mixer',gain=.65,channels=[
                dict(id='mallets',label='Xylophone',inputDb=12,gain=1),dict(id='bass',label='Bass',gain=.55),dict(id='drums',label='Drums',gain=.75)])],
            connections=[dict(source=[d,'out'],target=['console',c],gain=1) for d,c in (('xylo','mallets'),('bass','bass'),('kit','drums'))],master=['console','out']))
    print(out)


if __name__=='__main__':author()
