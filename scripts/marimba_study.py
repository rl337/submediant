"""Explicit fetch/development/freeze/evaluation commands for marimba transfer."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import platform
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'.env/data/marimba-transfer-v1'
OUTPUT=ROOT/'build/marimba-transfer-v1'
SOURCE='https://theremin.music.uiowa.edu/sound%20files/MIS/Percussion/Marimba/'
PROTOCOL=ROOT/'docs/inspiration/marimba-transfer-v1.protocol.json'


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def save_new(path,value):
    with path.open('x') as target:target.write(json.dumps(value,indent=2,allow_nan=False)+'\n')


def inputs():
    import numpy,scipy,soundfile
    protocol=json.loads(PROTOCOL.read_text());sources={}
    for role,spec in protocol['sources'].items():
        actual=sha256((DATA/spec['file']).read_bytes()).hexdigest()
        if actual!=spec['sha256']:raise ValueError('Source hash mismatch: '+role)
        sources[role]=actual
    paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__).resolve(),ROOT/'scripts/instrument_study.py']
    code={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths}
    return dict(protocol=protocol,protocol_sha256=sha256(PROTOCOL.read_bytes()).hexdigest(),sources=sources,code=code,
        environment=dict(python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,
                         soundfile=soundfile.__version__,libsndfile=soundfile.__libsndfile_version__))


def service():
    from pyiv import get_injector
    from submediant.marimba_transfer import MarimbaStudyConfig,MarimbaStudy
    return get_injector(MarimbaStudyConfig()).inject(MarimbaStudy)


def fit():
    from submediant.marimba_reference import read_marimba_scale
    OUTPUT.mkdir(parents=True,exist_ok=True)
    if (OUTPUT/'fit.freeze.json').exists() or (OUTPUT/'test-access.json').exists():
        raise ValueError('Study closed; do not overwrite freeze or retrain after test access')
    registration=inputs()
    save_new(OUTPUT/'registration.json',dict(registration,utc=datetime.now(timezone.utc).isoformat()))
    hits,source=read_marimba_scale(DATA/'Marimba.yarn.mf.C4B4.aif',60)
    result=service().fit(hits)
    if inputs()!=registration:raise ValueError('Inputs changed while fitting')
    document=dict(registration,development_source=source,fit=result)
    document['freeze_sha256']=digest(document)
    save_new(OUTPUT/'fit.freeze.json',document)
    print(json.dumps(dict(selected=result['selected'],validation={k:v['validation']['mean_loss'] for k,v in result['candidates'].items()})))


def checked_freeze():
    document=json.loads((OUTPUT/'fit.freeze.json').read_text())
    expected=document.pop('freeze_sha256')
    if digest(document)!=expected:raise ValueError('Freeze digest mismatch')
    current=inputs()
    if any(document[k]!=v for k,v in current.items()):raise ValueError('Study inputs changed after freeze')
    document['freeze_sha256']=expected
    return document


def evaluate():
    from submediant.marimba_reference import read_marimba_scale
    from submediant.marimba_transfer import MarimbaProfile,TEST
    document=checked_freeze()
    save_new(OUTPUT/'test-access.json',dict(freeze_sha256=document['freeze_sha256'],utc=datetime.now(timezone.utc).isoformat()))
    result=dict(freeze_sha256=document['freeze_sha256'],selected=document['fit']['selected'],pitches=list(TEST),
                limitations=document['protocol']['gaps'])
    try:
        hits,source=read_marimba_scale(DATA/'Marimba.yarn.mf.C3B3.aif',48)
        study=service()
        metrics={name:study.metrics(MarimbaProfile(**item['profile']),hits) for name,item in document['fit']['candidates'].items()}
        result.update(status='completed-frozen-evaluation',source=source,candidates=metrics,
            tuned_minus_uniform=metrics['tuned-marimba']['mean_loss']-metrics['uniform-beam']['mean_loss'])
    except (ValueError,OSError,RuntimeError) as exc:
        result.update(status='inconclusive-quality-or-render-gate',error=str(exc),failed_pitches=list(TEST))
    save_new(OUTPUT/'evaluation.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('source','candidates')},indent=2))
    if 'candidates' in result:print(json.dumps({k:v['mean_loss'] for k,v in result['candidates'].items()}))


def audition():
    import numpy as np
    import wave
    from submediant.marimba_transfer import MarimbaProfile
    document=checked_freeze();study=service();records={}
    # Identical explicitly authored arpeggio/roll score and gain for both priors.
    events=[(i*12000,p,.8) for i,p in enumerate((60,64,67,72-1,67,64,60,55))]
    events.extend((96000+i*3000,60 if i%2==0 else 67,.6) for i in range(16))
    events.extend(((150000,60,.7),(150000,67,.7)))
    for name,item in document['fit']['candidates'].items():
        profile=MarimbaProfile(**item['profile'])
        kernels={p:study.renderer.render(profile.response(p)).samples for p in sorted({p for _,p,_ in events})}
        frames=max(start+len(kernels[p]) for start,p,_ in events);samples=np.zeros(frames)
        for start,p,velocity in events:samples[start:start+len(kernels[p])]+=kernels[p]*velocity
        peak=float(np.max(np.abs(samples)))
        if peak>=1:raise ValueError('Audition exceeds fixed-gain headroom')
        path=OUTPUT/f'{name}.wav'
        with wave.open(str(path),'wb') as output:
            output.setnchannels(1);output.setsampwidth(2);output.setframerate(24000)
            output.writeframes(np.rint(samples*32767).astype('<i2').tobytes())
        records[name]=dict(file=str(path),frames=frames,peak=peak,wav_sha256=sha256(path.read_bytes()).hexdigest())
    (OUTPUT/'auditions.json').write_text(json.dumps(dict(events=events,outputs=records,
        qualification='Synthetic original phrase; common score/gain, no post-render normalization; lower pitches are extrapolations.'),indent=2)+'\n')
    print(json.dumps(records,indent=2))


def fetch():
    DATA.mkdir(parents=True,exist_ok=True)
    records=[]
    for register in ('C4B4','C3B3'):
        name=f'Marimba.yarn.mf.{register}.aif';path=DATA/name
        if not path.exists():
            # System curl uses the host trust store; TLS verification stays on.
            payload=subprocess.run(['curl','--fail','--location','--silent','--show-error',
                '--max-time','60','--max-filesize','67108864',SOURCE+name],check=True,capture_output=True).stdout
            if not 0<len(payload)<=64*1024*1024:raise ValueError('Reference file exceeds bound')
            if payload[:4]!=b'FORM':raise ValueError('Expected AIFF reference')
            with path.open('xb') as destination:destination.write(payload)
        records.append(dict(file=name,url=SOURCE+name,sha256=sha256(path.read_bytes()).hexdigest(),decoded=False))
    manifest=DATA/'sources.json'
    payload=json.dumps(records,indent=2)+'\n'
    if manifest.exists() and manifest.read_text()!=payload:raise ValueError('Reference bytes changed')
    if not manifest.exists():manifest.write_text(payload)
    print(payload)


def run(action):
    if action=='fetch':fetch()
    elif action=='develop':
        from submediant.marimba_reference import read_marimba_scale
        OUTPUT.mkdir(parents=True,exist_ok=True)
        if (OUTPUT/'fit.freeze.json').exists() or (OUTPUT/'test-access.json').exists():
            raise ValueError('Development is closed after freeze or test access')
        _,record=read_marimba_scale(DATA/'Marimba.yarn.mf.C4B4.aif',60)
        (OUTPUT/'development.json').write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps(record,indent=2))
    elif action=='fit':fit()
    elif action=='evaluate':evaluate()
    elif action=='audition':audition()
    else:raise ValueError('Unknown marimba command: '+action)
