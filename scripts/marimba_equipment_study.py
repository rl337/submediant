"""Package the frozen response and render its ordinary native equipment panel."""
from hashlib import sha256
import json
from pathlib import Path
import wave
import numpy as np
from submediant.component_model import require

ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'build/marimba-validation-v1'
SOURCE=ROOT/'examples/performance/bach-marimba'
OUTPUT=ROOT/'build/marimba-equipment'
MODEL_ID='5723447a9ec4cd073a5d44affc4b57ba6fe2d5126f81e5fc8f3678d323396bca'


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def package():
    import scipy
    from submediant.sonic_model import SonicModel
    from submediant.marimba_dsp import MarimbaResponseRenderer
    model=SonicModel.parse((STUDY/'register-model.json').read_text())
    require(model.identity==MODEL_ID,'Frozen marimba model changed')
    renderer=MarimbaResponseRenderer();pins=[]
    for note in model.notes:
        values=renderer.render(note.response)
        pins.append(dict(pitch=note.pitch,frames=len(values),float64le_sha256=sha256(values.astype('<f8').tobytes()).hexdigest()))
    destination=ROOT/'src/submediant/data/marimba/register-v1.json'
    write(destination,dict(format='submediant.pinned-marimba-profile',version=1,id='effective-marimba-register-v1',
        model=json.loads(model.to_json()),pins=pins,numpyVersion=np.__version__,scipyVersion=scipy.__version__,
        qualification='Effective fitted yarn-mallet response, not recovered physical dimensions. Reference dataset redistribution licensing and physical measurements remain unresolved. No reference recordings are packaged. Float64 pins qualify this numerical environment, not cross-platform bit identity.'))
    print(destination)


def prepare():
    song=json.loads((STUDY/'bach-arrangement.json').read_text())
    song['title']='Bach BWV 846 - alternating marimba study'
    for note in song['parts'][0]['notes']:note['voice']=f"bar-{note['pitch']}"
    write(SOURCE/'song.json',song)
    write(SOURCE/'binding.json',dict(format='submediant.binding',version=1,assignments=[dict(part='marimba',device='marimba')]))
    studio=dict(format='submediant.equipment-studio',version=1,id='bach-marimba',layoutStyle='compound',
        devices=[dict(id='marimba',label='MARIMBA / YARN',kind='marimba',level=.55,showComponents=False),
                 dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['marimba','out'],target=['mix','in'],gain=1)],master=['mix','out'])
    write(SOURCE/'marimba.equipment.json',studio)
    # A short ensemble proof uses the same authored pitches/rhythm below and
    # doubles the upper line one octave higher on xylophone.
    duet=json.loads(json.dumps(song));duet['title']='Bach study - marimba and xylophone'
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
    stem='mallet-duet' if duet else 'bach-marimba'
    wav=OUTPUT/f'{stem}.wav';movie=OUTPUT/f'{stem}.mp4'
    with EquipmentStudio(studio).session(song,binding).export(wav,movie if video else None,options=VideoOptions(fps=12)) as result:
        record=dict(wavSha256=result.wav_sha256,renderId=result.render_id,frames=result.frames,
                    layout=[result.layout.width,result.layout.height],signals=len(result.signals))
    prior=STUDY/'register-bach-arrangement.wav'
    if prior.exists() and not duet:
        require(sha256(prior.read_bytes()).hexdigest()=='1db66ba9eb6f2086545a24db19a31ec4b1787e19bdaaf9fd95352a3b59ec7153','Prior performance changed')
        with wave.open(str(prior),'rb') as stream:expected=stream.readframes(stream.getnframes())
        with wave.open(str(wav),'rb') as stream:actual=stream.readframes(stream.getnframes())
        require(actual[:len(expected)]==expected and not any(actual[len(expected):]),'Native Bach differs from frozen performance PCM')
        record['priorPerformancePcmExact']=True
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
