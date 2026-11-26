"""Performance-conditioned rerun of bowed source/dynamic fits and corpus diagnostics."""
import argparse,zipfile,platform,sys
from pathlib import Path
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from scripts import bowed_dynamic_layers_study as layers
from scripts import bowed_source_response_study as source
from scripts.bowed_movement_comparison import notes_for,errors
from scripts.bowed_reference_movement import MovementConfig,ReferenceMovementTracker
from scripts.urmp_expression_study import PerformanceObserver
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest,studio_replay
from submediant.bowed_physics import definition
from submediant.phrase_directions import BeatClock
from submediant.component_model import identity
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
read=source.read
DYNAMICS=('pp','mf','ff')

def register(layer_path,source_path,out):
    if out.exists():raise ValueError('Use a new output directory')
    layers.audit(layer_path);source.audit(source_path);lp=read(layer_path/'protocol.json');sp=read(source_path/'protocol.json');assert lp['parent']==sp['parent'];parent=Path(lp['parent'])
    rows=read(parent/'samples.json')['rows'];assert len({r['key'] for r in rows})==len(rows)
    assert all(r['source']['role'] in ('train','development','evaluation') for r in rows)
    candidates={};layer_ids={};source_ids={}
    for fam in lp['candidates']:
        union=[];layer_ids[fam]=[];source_ids[fam]=[]
        for src,dest in ((lp['candidates'][fam],layer_ids[fam]),(sp['candidates'][fam],source_ids[fam])):
            for raw in src:
                source.SourceResponseModel.parse(canonical_json(raw))
                if raw not in union:union.append(raw)
                dest.append(union.index(raw))
        candidates[fam]=union
    old={};lf=read(layer_path/'frozen.json')['selections'];sf=read(source_path/'frozen.json')['selections']
    for fam in candidates:
        old[fam]={src:{label:candidates[fam].index(choice['model']) for label,choice in arms.items()} for src,arms in sf[fam].items()}
        old[fam]['layers']={label:candidates[fam].index(choice['model']) for label,choice in lf[fam].items()}
    counts={f:sum(r['key'] in sp['trainKeys'] and r['source']['family']==f and r['source']['source']=='tinysol' for r in rows) for f in candidates}
    training_cap=sum(counts[f]*len(candidates[f]) for f in candidates)+4*sum(r['key'] in sp['trainKeys'] and r['source']['source']=='iowa' for r in rows)
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    save(out/'protocol.json',dict(version=1,parent=str(parent),inputs={str(path.resolve()/'complete.json'):digest(path/'complete.json') for path in (layer_path,source_path,parent)},code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        candidates=candidates,layerIds=layer_ids,sourceIds=source_ids,old=old,train=sp['trainKeys'],evaluation=sp['evaluationKeys'],auditions=lp['auditions'],trainingRenderCap=training_cap,analysisRenderCap=len(rows)*2*21,
        environment=dict(python=sys.version,numpy=np.__version__,platform=platform.platform()),
        objective='v1 inherited fixed reference-onlyH1-H16+fullcomplement masks and8192FFT; sameweights androws. Newselection uses reference-conditionedAM+qualifiedpitch, fallbackconstantmeanpitch. Alleligiblefitrows retained. Score100sqrt(weightedmean squaredHellinger). No gain fitting. Sourcegrid andlayergrid remain separate experiments.',
        controls='Freeze all771 reference-onlycontrols before fitting, using previous40msRMS/10msHop/16AMknots and40–80ms pitchwindow/10mshop±100cents correlation.8,coverage.8,maxgap40ms,64pitchknots. No threshold changes. Evaluation controls are target-conditioned reconstruction, not prediction.',
        diagnostics='All771clips baselineflat/baselinematched/oldselectedmatched/newselectedmatched; source-separated,train vsnontrain,processed andpitchquality strata. Fullreferencequantile bands,finespectrum,harmonicdeficits,attack/interior,body-disabled,AM/pitch error. Acceptedtrajectory mask sensitivity separatelynamed; primarymasks unchanged. No newcross-corpusreference metric.',
        scope='Current bowed source-coupling,dynamic response,independentdynamic layers andsupportingresidualanalysis. Earliergeometrysearch/unrelatedinstruments notrefit. No productionpromotion.',licensing=sp['licensing'],limitations=sp['limitations']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')));print('Registered',len(rows),'corpus clips; training cap',training_cap,flush=True)

def protocol(out,live=True):
    p=read(out/'protocol.json');assert digest(out/'protocol.json')==read(out/'registered.json')['protocolHash']
    for n,h in p['inputs'].items():assert digest(Path(n))==h
    source.audit_parent(Path(p['parent']));assert digest(out/'source.zip')==p['archiveHash']
    if live:
        root=Path(__file__).resolve().parents[1]
        for n,h in p['code'].items():assert digest(root/n)==h,'Source changed '+n
    return p

def controls(out):
    p=protocol(out);parent=Path(p['parent']);rows=read(parent/'samples.json')['rows'];inv=read(parent/'protocol.json')['inventory'];inj=get_injector(MovementConfig());tracker=inj.inject(ReferenceMovementTracker);observer=inj.inject(PerformanceObserver);folder=out/'controls';folder.mkdir();index={}
    for r in rows:
        x,meta=source.load(r['source'],inv[r['key']]);assert meta['onset_frame']==r['preprocessing']['onset_frame'] and abs(meta['f0']-r['preprocessing']['f0'])<1e-8
        f0,tr=tracker.track(x,meta['f0']);event=dict(index=0,start_frame=0,duration_frames=24000,hz=meta['f0'],cents=100*r['pitchCorrectionSemitones'],pitch=r['source']['pitch'])
        obs=observer.analyze(x,[event],0,f0);obs['notes'][0]['evidence']['pitch']['source']='Estimated pitch-conditioned autocorrelation, not published F0'
        name=f"{r['index']:04d}.json";save(folder/name,dict(observation=obs,tracking=tr,event=event));status=obs['notes'][0]['evidence']['pitch']['status']
        index[r['key']]=dict(path='controls/'+name,sha256=digest(folder/name),pitchStatus=status)
        if len(index)%150==0:print('Extracted',len(index),'controls',flush=True)
    protocol(out);save(out/'controls-complete.json',dict(index=index,protocolHash=digest(out/'protocol.json')));print('Frozen controls',len(index),'tracked',sum(v['pitchStatus']=='tracked' for v in index.values()),flush=True)

def control_data(out):
    manifest=read(out/'controls-complete.json');assert manifest['protocolHash']==digest(out/'protocol.json');result={}
    for key,v in manifest['index'].items():assert digest(out/v['path'])==v['sha256'];result[key]=read(out/v['path'])
    return result

class MatchedProbe(source.NativeProbe):
    def __init__(self,controls):super().__init__();self.controls=controls
    def resolved(self,r,m):
        d=definition(m);notes=notes_for(r,self.controls[r['key']]['observation']['notes'][0],'both')
        return d,self.performer.resolve(d,notes,(),BeatClock(120))
    def outputs(self,r,m,matched=True,frames=24000):
        d,notes=self.resolved(r,m) if matched else super().resolved(r,m);self.calls+=1
        return self.factory.create(d).process(notes,{},frames).outputs,d,notes

def metric(probe,row,power,t):
    value=source.measure(power,t);hz=np.fft.rfftfreq(8192,1/24000);mask=hz>=4.5*row['preprocessing']['f0'];value.update(upperShare=float(power[mask].sum()/power.sum()),referenceUpperShare=float(t[0][mask].sum()/t[0].sum()));return value

def choose(rows,results,ids,payloads):
    scores={i:source.score(rows,results[str(i)]) for i in ids};best=min(ids,key=lambda i:scores[i]);return dict(cell=best,score=scores[best],model=payloads[best],nearBest=[dict(cell=i,score=scores[i]) for i in ids if scores[i]<=scores[best]+.5],scores={str(i):s for i,s in scores.items()})

def fit(out):
    p=protocol(out);data=control_data(out);probe=MatchedProbe(data);parent=Path(p['parent']);rows=[r for r in read(parent/'samples.json')['rows'] if r['key'] in p['train']];selections={};folder=out/'training';folder.mkdir()
    for fam,payloads in p['candidates'].items():
        selections[fam]={}
        for src in ('iowa','tinysol'):
            rr=[r for r in rows if r['source']['family']==fam and r['source']['source']==src];prepared={r['key']:source.target(parent,r) for r in rr};source_ids=p['sourceIds'][fam]
            ids=list(range(len(payloads))) if src=='tinysol' else [source_ids[i] for i,(_,k) in enumerate(source.CELLS) if k==0];results={}
            for j,i in enumerate(ids):
                model=source.SourceResponseModel.parse(canonical_json(payloads[i]));mm={}
                for r in rr:
                    power=probe.analyzer.mean_spectrum(probe.render(r,model));mm[r['key']]=metric(probe,r,power,prepared[r['key']]);assert probe.calls<=p['trainingRenderCap']
                results[str(i)]=mm
                if j%10==0:print('Fit',fam,src,j,'/',len(ids),'native renders',probe.calls,flush=True)
            choices={'baseline':[source_ids[0]],'sourceOnly':[source_ids[i] for i,(_,k) in enumerate(source.CELLS) if k==0]}
            if src=='tinysol':choices.update(dynamicOnly=[source_ids[i] for i,(a,k) in enumerate(source.CELLS) if a==0],joint=source_ids)
            selections[fam][src]={label:choose(rr,results,eligible,payloads) for label,eligible in choices.items()}
            if src=='tinysol':selections[fam]['layers']={label:choose(rr if label=='pooled' else [r for r in rr if r['source']['dynamic']==label],results,p['layerIds'][fam],payloads) for label in ('pooled',*DYNAMICS)}
            save(folder/f'{fam}-{src}.json',results)
        print('Frozen family candidates',fam,{group:{label:v['cell'] for label,v in arms.items()} for group,arms in selections[fam].items()},flush=True)
    protocol(out);control_data(out);save(out/'fit-complete.json',dict(training={f.name:digest(f) for f in folder.iterdir()},renders=probe.calls,controlsHash=digest(out/'controls-complete.json'),protocolHash=digest(out/'protocol.json')));save(out/'frozen.json',dict(selections=selections,fitHash=digest(out/'fit-complete.json')))

def frozen(out):
    f=read(out/'frozen.json');assert f['fitHash']==digest(out/'fit-complete.json');fit=read(out/'fit-complete.json');assert fit['controlsHash']==digest(out/'controls-complete.json') and fit['protocolHash']==digest(out/'protocol.json')
    for n,h in fit['training'].items():assert digest(out/'training'/n)==h
    return f['selections']

def arms_for(p,selected,row):
    s=row['source'];fam=s['family'];src=s['source'];arms={'baseline':0}
    for age,choices in (('old',p['old'][fam]),('new',selected[fam])):
        for name,choice in choices[src].items():
            if name!='baseline':arms[age+'-source-'+name]=choice if age=='old' else choice['cell']
        if src=='tinysol':
            for name,label in (('pooled','pooled'),('independent',s['dynamic'])):
                choice=choices['layers'][label];arms[age+'-layer-'+name]=choice if age=='old' else choice['cell']
    return arms

def trajectory_target(t,row,data):
    tr=data['tracking'];freq=np.array(tr['track_hz']);times=np.array(tr['times_seconds']);valid=(freq>0)&(times>=.2)&(times<=.9)
    if data['observation']['notes'][0]['evidence']['pitch']['status']!='tracked' or not valid.any():return None
    lo=min(float(freq[valid].min()),row['preprocessing']['f0']);hi=max(float(freq[valid].max()),row['preprocessing']['f0']);hz=np.fft.rfftfreq(8192,1/24000);width=2*24000/8192
    masks=np.array([(hz>=h*lo-width)&(hz<=h*hi+width) for h in range(1,17)]);overlap=masks.sum(axis=0)>1
    for i in range(16):
        if (i+1)*lo-width<=0 or (i+1)*hi+width>=12000 or np.any(masks[i]&overlap):masks[i]=False
    w=np.vstack((masks,~masks.any(axis=0)));assert np.all(w.sum(axis=0)==1)
    return t[0],t[1],w,w@t[0]/t[0].sum()

def analyze(out):
    p=protocol(out);selected=frozen(out);data=control_data(out);parent=Path(p['parent']);rows=read(parent/'samples.json')['rows'];inv=read(parent/'protocol.json')['inventory'];probe=MatchedProbe(data);movement=get_injector(MovementConfig());observer=movement.inject(PerformanceObserver);tracker=movement.inject(ReferenceMovementTracker)
    timbre=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
    folder=out/'analysis';folder.mkdir();index=[]
    for r in rows:
        key=r['key'];x,_=source.load(r['source'],inv[key]);t=source.target(parent,r);sensitivity=trajectory_target(t,r,data[key]);arms=arms_for(p,selected,r);cells={};detailed={};primary_old='old-layer-independent' if r['source']['source']=='tinysol' else 'old-source-sourceOnly';primary_new=primary_old.replace('old-','new-',1)
        detail_ids={arms['baseline'],arms[primary_old],arms[primary_new]};notes_signature=None
        for i in sorted(set(arms.values())):
            model=source.SourceResponseModel.parse(canonical_json(p['candidates'][r['source']['family']][i]))
            for condition in ('flat','matched'):
                native,d,resolved=probe.outputs(r,model,condition=='matched');y=native['out'];power=probe.analyzer.mean_spectrum(y);value=metric(probe,r,power,t)
                if i==0 and condition=='flat':np.testing.assert_allclose(power,t[1],atol=1e-22,rtol=0)
                if condition=='matched':
                    sig=identity(resolved)
                    if notes_signature is not None:assert sig==notes_signature
                    notes_signature=sig
                value['trajectoryMaskScore']=source.measure(power,sensitivity)['score'] if sensitivity is not None else None
                cells[f'{i}-{condition}']=value
                if (condition=='matched' and i in detail_ids) or (i==0 and condition=='flat'):
                    diag=probe.analyzer.compare(x,y,(min(r['preprocessing']['pitch_windows']),max(r['preprocessing']['pitch_windows'])),r['preprocessing']['f0']);diag['events']=probe.analyzer.events(x,y,[(0,2400,'attack'),(3600,21600,'interior')])
                    body=native['body']*d.level.as_dsp_float();np.testing.assert_allclose(y,d.level.as_dsp_float()*(native['pitched']+native['body']+native['bite']),rtol=0,atol=2e-14)
                    removed=probe.analyzer.mean_spectrum(y-body);diag['bodyDisabledShapeError']=source.measure(removed,t)['fineShapeErrorPercent']
                    gain=float(np.sqrt(np.mean(x*x)/np.mean(y*y)));fixed=lambda q:100*float(np.sqrt(((np.sqrt(t[0])-gain*np.sqrt(q))**2).sum()/t[0].sum()));diag['bodyDisabledFixedGainError']=fixed(removed);diag['fullFixedGainError']=fixed(power)
                    diag['sharedTimbre']=timbre.compare(x,y,sample_rate=24000,fundamental_hz=r['preprocessing']['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Qualified reference median F0; movement controls frozen separately')
                    f0=np.column_stack((data[key]['tracking']['times_seconds'],data[key]['tracking']['track_hz']));diag['movement']=errors(observer,tracker,x,y,data[key]['event'],f0,r['preprocessing']['f0']);detailed[f'{i}-{condition}']=diag
                assert probe.calls<=p['analysisRenderCap']
        item=dict(key=key,index=r['index'],source=r['source'],pitchStatus=data[key]['observation']['notes'][0]['evidence']['pitch']['status'],arms=arms,cells=cells,detailed=detailed,performanceIdentity=notes_signature,primaryOld=primary_old,primaryNew=primary_new)
        name=f"{r['index']:04d}.json";save(folder/name,item);index.append(dict(path='analysis/'+name,sha256=digest(folder/name)))
        if len(index)%75==0:print('Analyzed',len(index),'/',len(rows),'renders',probe.calls,flush=True)
    protocol(out);control_data(out);frozen(out);save(out/'analysis-complete.json',dict(index=index,renders=probe.calls,frozenHash=digest(out/'frozen.json')))

def audit(out):
    p=protocol(out,False);control_data(out);frozen(out)
    with zipfile.ZipFile(out/'source.zip') as z:
        for n,h in p['code'].items():assert sha256(z.read(n)).hexdigest()==h
    for name,h in read(out/'complete.json').items():assert digest(out/name)==h
    print('Verified performance-matched analysis',out)

def main(arguments=None):
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    s=sub.add_parser('register');s.add_argument('layers',type=Path);s.add_argument('source',type=Path);s.add_argument('out',type=Path)
    for name in ('controls','fit','analyze','report','audit'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.command=='register':register(a.layers,a.source,a.out)
    elif a.command=='report':
        from scripts.bowed_matched_analysis_report import run
        run(a.out)
    else:globals()[a.command](a.out)
if __name__=='__main__':main()
