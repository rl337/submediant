"""Reference-conditioned movement sidecar; never refits frozen dynamic models."""
from pathlib import Path
from dataclasses import replace
import zipfile
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from scripts.bowed_dynamic_layers_study import (audit,read,save,digest,NativeProbe,SourceResponseModel,canonical_json,load,probe_note,BendPoint,SourceResponseConfig,BlockOptions,BowedInterpretationOptions,BowAmplitudeShape,PerformanceMode,rms_match,studio_replay)
from scripts.bowed_reference_movement import MovementConfig,ReferenceMovementTracker
from scripts.urmp_expression_study import PerformanceObserver
from scripts.physical_modeler import snapshot
from submediant.bowed_physics import definition
from submediant.phrase_directions import BeatClock
from submediant.component_model import identity

DYNAMICS=('pp','mf','ff')
CONDITIONS=('flat','amplitude','pitch','both')
def notes_for(row,control,condition):
    n=replace(probe_note(row['source']),bends=(BendPoint(0,row['pitchCorrectionSemitones']),))
    if condition in ('amplitude','both'):n=replace(n,bow=replace(n.bow,amplitude=BowAmplitudeShape.from_dict(control['amplitude'])))
    if condition in ('pitch','both'):n=replace(n,bends=tuple(BendPoint(**b) for b in control['bends']))
    return (n,)

def errors(observer,tracker,reference,generated,event,reftrack,anchor):
    c,_,rd,_,_,_=observer.envelope(reference,[event],0);_,_,md,_,_,_=observer.envelope(generated[:24000],[event],0);use=(c>=3600)&(c<=21600);delta=md[use]-rd[use];delta-=np.mean(delta)
    track,_=tracker.track(generated[:24000],anchor);valid=(reftrack[:,1]>0)&(track[:,1]>0)&(track[:,0]>=.15)&(track[:,0]<=.9)
    return dict(envelopeShapeDbRmse=float(np.sqrt(np.mean(delta**2))),pitchSharedFrames=int(valid.sum()),pitchTrajectoryCentsRmse=float(np.sqrt(np.mean((1200*np.log2(track[valid,1]/reftrack[valid,1]))**2))) if valid.any() else None)

def run(study,out):
    import soundfile as sf
    if out.exists():raise ValueError('Use a new sidecar directory')
    audit(study);p=read(study/'protocol.json');frozen=read(study/'frozen.json');parent=Path(p['parent']);rows={r['key']:r for r in read(parent/'samples.json')['rows']};inventory=read(parent/'protocol.json')['inventory'];probe=NativeProbe();inj=get_injector(MovementConfig());observer=inj.inject(PerformanceObserver);tracker=inj.inject(ReferenceMovementTracker)
    out.mkdir();files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    save(out/'protocol.json',dict(version=1,study=str(study.resolve()),studyHash=digest(study/'complete.json'),sourceHashes={n:sha256(v).hexdigest() for n,v in files.items()},archiveHash=digest(out/'source.zip'),auditions=p['auditions'],conditions=CONDITIONS,
        method='Same-reference reconstruction, not model fitting or new validation. Shared reference-derived16knotAMand64knotpitch controls for allmodels. Nativevelocity fixedbycorpusdynamic; AMdoesnotinferforceoradjustinstantaneoustimbre. 40msRMS/10mshop; qualifiedpitchtracker40–80mswindow/10mshop±100cents, correlation>=.8. Coverage>=.8,gaps<=40ms elsefixedmedianpitch. Nativeattack/release retained; boundaryholdexplicit. RMSmatching.15–.9s onceperfullclip+commonheadroom. Originalfittingscores unchanged.',licensing=p['licensing']))
    controls={};references={};tracks={};events={}
    for fam,groups in p['auditions'].items():
        for keys in groups:
            for key in keys.values():
                if key in controls:continue
                row=rows[key];x,_=load(row['source'],inventory[key]);anchor=row['preprocessing']['f0'];f0,tracking=tracker.track(x,anchor)
                event=dict(index=0,start_frame=0,duration_frames=24000,hz=anchor,cents=100*row['pitchCorrectionSemitones'],pitch=row['source']['pitch'])
                obs=observer.analyze(x,[event],0,f0);pitch=obs['notes'][0]['evidence']['pitch'];pitch['source']='Locally estimated pitch-conditioned normalized autocorrelation; not published frame metadata'
                valid=f0[:,1]>0;tracking['accepted_cents_range']=([float(np.min(1200*np.log2(f0[valid,1]/anchor))),float(np.max(1200*np.log2(f0[valid,1]/anchor)))]) if valid.any() else None
                controls[key]=dict(observation=obs,tracking=tracking);references[key]=x;tracks[key]=f0;events[key]=event
    save(out/'controls.json',controls);controlhash=digest(out/'controls.json')
    class Tiny(SourceResponseConfig):
        def get_block_options(self):return BlockOptions(137)
        def get_bowed_interpretation_options(self):return BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat(),performance_mode=PerformanceMode.NON_EXPRESSIVE)
    reports=[]
    for fam,groups in p['auditions'].items():
        choices=frozen['selections'][fam]
        for register,keys in zip(('low','middle','high'),groups):
            folder=out/f'{fam}-{register}';folder.mkdir();audio={};metrics=[];signatures={}
            for dyn in DYNAMICS:
                key=keys[dyn];row=rows[key];x=references[key];audio['reference-'+dyn]=x;control=controls[key]['observation']['notes'][0]
                for arm in ('baseline','pooled','independent'):
                    i=0 if arm=='baseline' else choices['pooled' if arm=='pooled' else dyn]['cell'];model=SourceResponseModel.parse(canonical_json(p['candidates'][fam][i]));d=definition(model)
                    for condition in CONDITIONS:
                        notes=notes_for(row,control,condition);resolved=probe.performer.resolve(d,notes,(),BeatClock(120));sig=identity(resolved);signature_key=(dyn,condition)
                        if signature_key in signatures:assert signatures[signature_key]==sig
                        signatures[signature_key]=sig
                        y=probe.factory.create(d).process(resolved,{},36000).outputs['out']
                        if condition=='flat':np.testing.assert_array_equal(y,probe.render(row,model,36000))
                        if register=='middle' and condition=='both':np.testing.assert_array_equal(y,studio_replay(d,notes,36000,Tiny,folder))
                        name=f'{arm}-{condition}-{dyn}';audio[name]=y;sf.write(folder/(name+'-raw.wav'),y,24000,subtype='FLOAT')
                        metric=errors(observer,tracker,x,y,events[key],tracks[key],row['preprocessing']['f0']);metric.update(arm=arm,dynamic=dyn,condition=condition,performanceIdentity=sig,tailPeak=float(abs(y[-240:]).max()))
                        metric['timbre']=probe.analyzer.compare(x,y[:24000],(min(row['preprocessing']['pitch_windows']),max(row['preprocessing']['pitch_windows'])),row['preprocessing']['f0']);metrics.append(metric)
            normalized={};gains={}
            for key,y in audio.items():normalized[key],gains[key]=rms_match(y)
            orders={'matched':['reference-'+d for d in DYNAMICS]+[f'{a}-both-{d}' for a in ('baseline','pooled','independent') for d in DYNAMICS],
                'movement-ab':['reference-'+d for d in DYNAMICS]+[f'{a}-{c}-{d}' for a,c in (('baseline','flat'),('baseline','both'),('independent','flat'),('independent','both')) for d in DYNAMICS]}
            headroom=min(1.,.9/max(float(abs(y).max()) for y in normalized.values()))
            for name,order in orders.items():sf.write(folder/(name+'.wav'),np.concatenate([v for key in order for v in (normalized[key]*headroom,np.zeros(6000))]),24000,subtype='PCM_24')
            reports.append(dict(family=fam,register=register,keys=keys,metrics=metrics,gains=gains,commonHeadroom=headroom,orders=orders));print('Rendered movement',fam,register,flush=True)
    save(out/'report.json',dict(tracks=reports,controlsHash=controlhash));assert digest(out/'controls.json')==controlhash;audit(study)
    for name,h in read(out/'protocol.json')['sourceHashes'].items():assert digest(Path(__file__).resolve().parents[1]/name)==h,'Source changed '+name
    save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in out.rglob('*') if f.is_file()})

def verify(out):
    p=read(out/'protocol.json');study=Path(p['study']);audit(study);assert digest(study/'complete.json')==p['studyHash']
    assert digest(out/'source.zip')==p['archiveHash']
    with zipfile.ZipFile(out/'source.zip') as z:
        for name,h in p['sourceHashes'].items():assert sha256(z.read(name)).hexdigest()==h
    for name,h in read(out/'complete.json').items():assert digest(out/name)==h
    print('Verified movement sidecar',out)
