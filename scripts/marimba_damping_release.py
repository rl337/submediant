"""Package accepted damping data and audition versioned native instruments."""
from pathlib import Path
from dataclasses import replace
import json
import zipfile
import wave
import numpy as np
import scipy
from submediant.component_model import require
from submediant.sonic_model import SonicModel
from submediant.marimba_dsp import MarimbaResponseRenderer
from scripts.mallet_timbre_backfill import checksum
from scripts.instrument_timbre_study import write_new

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'build/marimba-damping-blend-v1'
OUT=ROOT/'build/marimba-damping-release-v2'


def package():
    evaluation=json.loads((RUN/'evaluation.json').read_text());selection=json.loads((RUN/'selection.json').read_text())
    registration=json.loads((RUN/'registration.json').read_text())
    require(evaluation['accepted'] is True and all(evaluation['gates'].values()),'Damping candidate not accepted')
    require(evaluation['selectionSha256']==checksum(RUN/'selection.json') and selection['registrationSha256']==checksum(RUN/'registration.json'),'Selection evidence changed')
    from scripts.marimba_baseline_archive import BASE as oldpath
    require(checksum(oldpath)==registration['baselineSha256'],'Legacy profile changed')
    with zipfile.ZipFile(RUN/'source.zip') as archive:
        from hashlib import sha256
        for name,h in registration['code'].items():require(sha256(archive.read(name)).hexdigest()==h,'Frozen source archive changed')
    candidate=SonicModel.parse((RUN/'candidate-model.json').read_text());old=SonicModel.parse(json.dumps(json.loads(oldpath.read_text())['model']))
    require(candidate.identity==evaluation['candidateIdentity'],'Candidate identity changed')
    for a,b in zip(old.notes,candidate.notes):
        require(a.pitch==b.pitch and replace(b.response,modes=tuple(replace(n,t60_seconds=m.t60_seconds) for m,n in zip(a.response.modes,b.response.modes)))==a.response,'Candidate changed more than damping')
    renderer=MarimbaResponseRenderer();pins=[]
    from hashlib import sha256
    for note in candidate.notes:
        samples=renderer.render(note.response)
        require(np.isfinite(samples).all() and max(abs(samples))<1,'Invalid native response')
        pins.append(dict(pitch=note.pitch,frames=len(samples),float64le_sha256=sha256(samples.astype('<f8').tobytes()).hexdigest()))
    payload=dict(format='submediant.pinned-marimba-profile',version=1,id='effective-marimba-register-v2',
        model=json.loads(candidate.to_json()),pins=pins,numpyVersion=np.__version__,scipyVersion=scipy.__version__,
        qualification='Accepted constrained effective damping adjustment on previously examined recordings. 30 percent log-space blend, unchanged frequencies/amplitudes/contact. No physical measurement recovery; source redistribution licensing unresolved. V1 retained separately.')
    path=ROOT/'src/submediant/data/marimba/register-v2.json'
    if path.exists():require(json.loads(path.read_text())==payload,'Refusing to change packaged v2')
    else:write_new(path,payload)
    OUT.mkdir(parents=True,exist_ok=True)
    record=dict(profileSha256=checksum(path),v1Sha256=checksum(oldpath),evaluationSha256=checksum(RUN/'evaluation.json'),candidateIdentity=candidate.identity,pins=len(pins))
    if not (OUT/'package.json').exists():write_new(OUT/'package.json',record)
    print(json.dumps(record))


def audition():
    from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
    from submediant.marimba_profile import load_marimba_profile
    from scripts.marimba_baseline_archive import load_archived_baseline
    source=ROOT/'examples/performance/marimba-study'
    song=MusicalSong.load(source/'song.json');binding=PerformanceBinding.load(source/'binding.json')
    base=EquipmentStudioDefinition.load(source/'marimba.equipment.json');records=[]
    for version in ('1','2'):
        profile=load_archived_baseline() if version=='1' else load_marimba_profile()
        studio=replace(base,devices=tuple(replace(d,profile=profile) if d.id=='marimba' else d for d in base.devices))
        path=OUT/f'marimba-study-v{version}.wav'
        require(not path.exists(),'Audition already exists; preserve evidence')
        with EquipmentStudio(studio).session(song,binding).export(path) as result:
            records.append(dict(version=version,path=str(path),wavSha256=result.wav_sha256,frames=result.frames,renderId=result.render_id))
        with wave.open(str(path),'rb') as stream:
            params=stream.getparams();clip=stream.readframes(12*stream.getframerate())
        with wave.open(str(OUT/f'marimba-opening-v{version}.wav'),'wb') as target:
            target.setparams(params);target.writeframes(clip)
    prior=ROOT/'build/marimba-validation-v1/register-marimba-arrangement.wav'
    with wave.open(str(prior),'rb') as original,wave.open(str(OUT/'marimba-study-v1.wav'),'rb') as replay:
        while True:
            chunk=original.readframes(4096)
            if not chunk:break
            require(replay.readframes(len(chunk)//(original.getsampwidth()*original.getnchannels()))==chunk,'V1 reference PCM changed')
        require(not any(replay.readframes(replay.getnframes())),'V1 added non-silent tail')
    write_new(OUT/'audition.json',dict(renders=records,scoreSha256=checksum(source/'song.json'),
        v1ReferencePcmExact=True,gain='identical score/velocities/studio gain; no normalization',excerpt='First12seconds, cropped listening excerpt; full performances retained'))
    print(json.dumps(records,indent=2))


def breakdown():
    """Explain the rejected objective change without fitting or selecting again."""
    from pyiv import get_injector
    from scripts.marimba_damping_study import inputs,DampingConfig,DampingStudy,OUT as PRIOR
    baseline,hits,_=inputs();candidate=SonicModel.parse((PRIOR/'candidate-model.json').read_text())
    engine=get_injector(DampingConfig()).inject(DampingStudy);rows=[]
    for a,b in zip(baseline.notes,candidate.notes):
        if a.pitch%2==0:continue
        hit=hits[a.pitch];ref=engine.features.measure(hit.samples,hit.measured_f0);record=dict(pitch=a.pitch)
        for name,r in (('baseline',a.response),('fullCorrection',b.response),
                ('fundamentalOnly',replace(a.response,modes=(b.response.modes[0],*a.response.modes[1:]))),
                ('upperOnly',replace(a.response,modes=(a.response.modes[0],*b.response.modes[1:])))):
            actual=engine.features.measure(engine.renderer.render(r).samples,hit.measured_f0)
            square=((actual['vector']-ref['vector'])*engine.features.scale)**2
            record[name]=dict(temporal=float(square[:8].sum()),absoluteBands=float(square[8:19].sum()),relativeBands=float(square[19:30].sum()),level=float(square[30:].sum()))
        rows.append(record)
    names=('baseline','fullCorrection','fundamentalOnly','upperOnly')
    summary={name:{group:float(np.mean([r[name][group] for r in rows])) for group in rows[0][name]} for name in names}
    OUT.mkdir(parents=True,exist_ok=True)
    write_new(OUT/'rejected-fit-breakdown.json',dict(summary=summary,rows=rows,
        qualification='Post-hoc explanation only. Fundamental-only and upper-only ablations are not candidates and cannot alter frozen selection.'))
    print(json.dumps(summary,indent=2))


def diagnostics():
    from pyiv import get_injector
    from scripts.marimba_damping_study import inputs,DampingConfig,DampingStudy
    from submediant.marimba_profile import load_marimba_profile
    _,hits,_=inputs();engine=get_injector(DampingConfig()).inject(DampingStudy)
    from scripts.marimba_baseline_archive import load_archived_baseline
    old,new=load_archived_baseline(),load_marimba_profile();rows=[];lost=[]
    for pitch,hit in hits.items():
        records={}
        for name,profile in (('v1',old),('v2',new)):
            response=profile.response(pitch);ratios=tuple(m.frequency_hz/response.modes[0].frequency_hz for m in response.modes)
            records[name]=engine.timbre.compare_render(hit.samples,engine.renderer.render(response).samples,
                sample_rate=24000,fundamental_hz=hit.measured_f0,partial_ratios=ratios,anchor_source='measured reference f0; native declared modal ratios')
        for i,(a,b) in enumerate(zip(records['v1']['predicted']['partials'],records['v2']['predicted']['partials'])):
            if a['status']=='band-energy-only' and b['status']!='band-energy-only':lost.append([pitch,i+1])
        rows.append(dict(pitch=pitch,**records))
    write_new(OUT/'native-diagnostics.json',dict(rows=rows,lostPreviouslyAvailableNativeBands=lost,
        qualification='Retrospective native diagnostics on development recordings; neither version retuned or normalized.'))
    require(not lost,'Previously available native band disappeared')
    print(json.dumps(dict(notes=len(rows),lostPreviouslyAvailableNativeBands=lost)))
