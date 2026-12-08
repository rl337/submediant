"""Verify the current packaged response and render its native equipment panel."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'build/marimba-validation-v1'
SOURCE=ROOT/'examples/performance/marimba-study'
OUTPUT=ROOT/'build/marimba-equipment'


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def package():
    from submediant.marimba_equipment import MarimbaDefinition
    from submediant.marimba_dsp import MarimbaKernelProvider,MarimbaPreparationOptions,MarimbaResponseRenderer
    definition=MarimbaDefinition('marimba','Marimba')
    provider=MarimbaKernelProvider(MarimbaResponseRenderer(),MarimbaPreparationOptions())
    for pin in definition.profile.pins:provider.prepare(definition,(pin,))
    print(json.dumps(dict(profile=definition.profile.id,verifiedPins=len(definition.profile.pins))))


def prepare():
    song=json.loads((STUDY/'marimba-arrangement.json').read_text())
    song['title']='Marimba Steps - alternating bar study'
    for note in song['parts'][0]['notes']:note['voice']=f"bar-{note['pitch']}"
    write(SOURCE/'song.json',song)
    write(SOURCE/'binding.json',dict(format='submediant.binding',version=1,assignments=[dict(part='marimba',device='marimba')]))
    studio=dict(format='submediant.equipment-studio',version=1,id='marimba-study',layoutStyle='compound',
        devices=[dict(id='marimba',label='MARIMBA / YARN',kind='marimba',level=.55,showComponents=False),
                 dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['marimba','out'],target=['mix','in'],gain=1)],master=['mix','out'])
    write(SOURCE/'marimba.equipment.json',studio)
    # A short ensemble proof uses the same authored pitches/rhythm below and
    # doubles the upper line one octave higher on xylophone.
    duet=json.loads(json.dumps(song));duet['title']='Marimba Steps - marimba and xylophone'
    duet['durationFrames']=432000
    duet['parts'][0]['notes']=[n for n in duet['parts'][0]['notes'] if n['startFrame']+n['durationFrames']<=432000]
    upper=[]
    for note in duet['parts'][0]['notes']:
        if note['pitch']>=60:
            n=dict(note,pitch=note['pitch']+12,velocity=note['velocity']*.5,voice=f"bar-{note['pitch']+12}")
            upper.append(n)
    duet['parts'].append(dict(id='xylo',family='percussion',notes=upper))
    duet_studio=json.loads(json.dumps(studio));duet_studio['id']='mallet-duet'
    duet_studio['devices'].insert(1,dict(id='xylo',label='XYLOPHONE / HARDRUBBER',kind='xylophone',level=.55,showComponents=False))
    duet_studio['connections'].append(dict(source=['xylo','out'],target=['mix','in'],gain=1))
    write(SOURCE/'duet-song.json',duet);write(SOURCE/'duet.equipment.json',duet_studio)
    write(SOURCE/'duet-binding.json',dict(format='submediant.binding',version=1,
        assignments=[dict(part='marimba',device='marimba'),dict(part='xylo',device='xylo')]))
    print(SOURCE)


def render(video=False,duet=False):
    from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
    from submediant.studio_video import VideoOptions
    from scripts.xylophone_equipment_study import verify_video
    OUTPUT.mkdir(parents=True,exist_ok=True)
    song=MusicalSong.load(SOURCE/('duet-song.json' if duet else 'song.json'))
    binding=PerformanceBinding.load(SOURCE/('duet-binding.json' if duet else 'binding.json'))
    studio=EquipmentStudioDefinition.load(SOURCE/('duet.equipment.json' if duet else 'marimba.equipment.json'))
    stem='mallet-duet' if duet else 'marimba-study'
    wav=OUTPUT/f'{stem}.wav';movie=OUTPUT/f'{stem}.mp4'
    with EquipmentStudio(studio).session(song,binding).export(wav,movie if video else None,options=VideoOptions(fps=12)) as result:
        record=dict(wavSha256=result.wav_sha256,renderId=result.render_id,frames=result.frames,
                    layout=[result.layout.width,result.layout.height],signals=len(result.signals))
    if video:record.update(verify_video(wav,movie,record['frames']))
    write(OUTPUT/f"{stem}-{'video-verification' if video else 'verification'}.json",record)
    print(json.dumps(record),flush=True)


def run(action,ffmpeg=None):
    if action=='package':package()
    elif action=='prepare':prepare()
    elif action=='check':render()
    elif action in ('video','duet-video'):
        from scripts.xylophone_equipment_study import encoder_path
        with encoder_path(ffmpeg):render(True,action=='duet-video')
    else:raise ValueError('Unknown marimba equipment action')
