"""Frozen factorial diagnostic: independent corpus dynamics versus pooled source."""
import argparse, itertools, zipfile
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
import numpy as np
from scripts.bowed_source_response_study import (read, triples, NativeProbe, target, measure, score, SourceResponseModel, SourceResponse, parse_contact_candidate, canonical_json, audit_parent, load, SourceResponseConfig, BlockOptions, BowedInterpretationOptions, BowAmplitudeShape, PerformanceMode, probe_note, BendPoint)
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save, digest, studio_replay

DYNAMICS=('pp','mf','ff')
def grid(seed):
    base=SourceResponseModel.from_contact(seed,SourceResponse())
    models=[base]
    for offset,mult,mix in itertools.product((-.8,-.4,0,.4,.8),(.5,1,2),(0,.25,.5)):
        m=replace(base,rolloff=float(np.clip(seed.rolloff+offset,.5,2)),damping=float(np.clip(seed.damping*mult,0,.008)),response=SourceResponse(mix,0))
        if m not in models:models.append(m)
    return models

def register(parent,out):
    if out.exists():raise ValueError('Use a fresh directory')
    audit_parent(parent);base=read(parent/'protocol.json');rows=read(parent/'samples.json')['rows']
    train=triples([r for r in rows if r['source']['role']=='train'])
    evaluation=triples([r for r in rows if r['source']['role'] in ('development','evaluation')])
    # Parent role names are audited; explicitly exclude any reserved observations.
    if not evaluation:raise ValueError('No qualified nontraining triplets')
    keys=lambda groups:sorted(r['key'] for g in groups for r in g.values())
    candidates={f:[m.payload() for m in grid(parse_contact_candidate(canonical_json(s)))] for f,s in base['seeds'].items()}
    auditions={}
    for fam in candidates:
        assert not {g['mf']['source']['pitch'] for g in train if g['mf']['source']['family']==fam}&{g['mf']['source']['pitch'] for g in evaluation if g['mf']['source']['family']==fam}
        groups=sorted([g for g in evaluation if g['mf']['source']['family']==fam],key=lambda g:(g['mf']['source']['pitch'],g['mf']['source']['physical_string']))
        auditions[fam]=[{d:g[d]['key'] for d in DYNAMICS} for g in (groups[0],groups[len(groups)//2],groups[-1])]
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    save(out/'protocol.json',dict(version=1,parent=str(parent.resolve()),parentHash=digest(parent/'complete.json'),candidates=candidates,train=keys(train),evaluation=keys(evaluation),auditions=auditions,
        code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        method='Full deduplicated grid, baseline first strict minimum. Same renders and candidate inventory select pooled and pp/mf/ff separately. No smoothness constraint. Rolloff seed offsets[-.8,-.4,0,.4,.8] clipped[.5,2]; damping multipliers[.5,1,2] clipped[0,.008]; coupling[0,.25,.5]; dynamic slope zero.',
        objective='v1 stratum-weighted squared Hellinger on paired H1-H16 and full-domain complement,8192 FFT; report100sqrt(weightedloss). Independent dynamics share same pooled candidate set. Near-best within0.5 scorepoints, not statistical confidence.',
        fixed='Body,geometry,bowposition,contactfootprint,contactnoise,expression; observedF0 and namedstring inherited. TinySOL unprocessed complete triplets only. Iowa ff cannot identify dynamics and is excluded.',
        exposure='Historically Iowa-fitted seeds. Previously examined nontraining pitches, not pristine holdout. Corpus dynamics are labels, not calibrated force or acoustic amplitude. No parameter trend proves causality.',
        audition='Low/middle/high metadata-ordered nontraining groups before selection; each reference/baseline/pooled/independent pp,mf,ff. SustainedRMS[.15,.9]s target.08, one scalar per fullclip, commontrackheadroom. Not perceptual loudness calibration. Native1.5s,reference1s.',renderCap=15000,licensing=base['licensing'],limitations=base['limits']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered',len(keys(train)),'train',len(keys(evaluation)),'evaluation', {f:len(v) for f,v in candidates.items()},flush=True)

def protocol(out,live=True):
    p=read(out/'protocol.json');assert digest(out/'protocol.json')==read(out/'registered.json')['protocolHash']
    assert digest(Path(p['parent'])/'complete.json')==p['parentHash'];audit_parent(Path(p['parent']))
    assert digest(out/'source.zip')==p['archiveHash']
    if live:
        root=Path(__file__).resolve().parents[1]
        for path,h in p['code'].items():assert digest(root/path)==h,'Source changed '+path
    return p

def assess(probe,r,m,t):
    power=probe.analyzer.mean_spectrum(probe.render(r,m));value=measure(power,t)
    hz=np.fft.rfftfreq(8192,1/24000);mask=hz>=4.5*r['preprocessing']['f0']
    value.update(upperShare=float(power[mask].sum()/power.sum()),referenceUpperShare=float(t[0][mask].sum()/t[0].sum()))
    return value,power

def fit(out):
    p=protocol(out);parent=Path(p['parent']);rows=[r for r in read(parent/'samples.json')['rows'] if r['key'] in p['train']];probe=NativeProbe();selections={};training={}
    for fam,payloads in p['candidates'].items():
        rr=[r for r in rows if r['source']['family']==fam];targets={r['key']:target(parent,r) for r in rr};results={}
        for i,raw in enumerate(payloads):
            m=SourceResponseModel.parse(canonical_json(raw));mm={}
            for r in rr:
                mm[r['key']],power=assess(probe,r,m,targets[r['key']])
                if i==0:np.testing.assert_allclose(power,targets[r['key']][1],atol=1e-22,rtol=0)
                assert probe.calls<=p['renderCap']
            results[str(i)]=mm
            if i%10==0:print(fam,'cell',i,'renders',probe.calls,flush=True)
        selections[fam]={};training[fam]=dict(rows=results,scores={})
        for arm in ('pooled',*DYNAMICS):
            subset=rr if arm=='pooled' else [r for r in rr if r['source']['dynamic']==arm]
            scores=[score(subset,results[str(i)]) for i in range(len(payloads))];idx=int(np.argmin(scores));best=scores[idx]
            near=[dict(cell=int(i),score=scores[i],rolloff=payloads[i]['rolloff'],damping=payloads[i]['damping'],coupling=payloads[i]['response']['coupling_mix']) for i in np.argsort(scores) if scores[i]<=best+.5]
            selections[fam][arm]=dict(cell=idx,score=best,model=payloads[idx],nearBest=near)
            training[fam]['scores'][arm]=scores
        print('Selected',fam,{a:(s['cell'],round(s['score'],3)) for a,s in selections[fam].items()},flush=True)
    protocol(out);save(out/'training.json',dict(families=training,renders=probe.calls));save(out/'frozen.json',dict(selections=selections,trainingHash=digest(out/'training.json'),protocolHash=digest(out/'protocol.json')))


def rms_match(x):
    rms=float(np.sqrt(np.mean(x[3600:21600]**2)))
    if not np.isfinite(rms) or rms<1e-8:raise ValueError('No supported sustained RMS')
    gain=.08/rms;y=x*gain
    np.testing.assert_allclose(np.sqrt(np.mean(y[3600:21600]**2)),.08,rtol=1e-12)
    return y,gain

def evaluate(out):
    p=protocol(out);parent=Path(p['parent']);frozen=read(out/'frozen.json');assert frozen['trainingHash']==digest(out/'training.json');assert frozen['protocolHash']==digest(out/'protocol.json')
    rows=[r for r in read(parent/'samples.json')['rows'] if r['key'] in p['evaluation']];probe=NativeProbe();summary=[];details={};contrasts=[]
    for fam,choices in frozen['selections'].items():
        rr=[r for r in rows if r['source']['family']==fam];targets={r['key']:target(parent,r) for r in rr};ids=sorted({0,*[v['cell'] for v in choices.values()]});cells={}
        for i in ids:
            model=SourceResponseModel.parse(canonical_json(p['candidates'][fam][i]));cells[str(i)]={}
            for r in rr:
                value,power=assess(probe,r,model,targets[r['key']]);cells[str(i)][r['key']]=value
                if i==0:np.testing.assert_allclose(power,targets[r['key']][1],atol=1e-22,rtol=0)
        details[fam]=cells
        for arm in ('baseline','pooled','independent'):
            mm={r['key']:cells[str(0 if arm=='baseline' else choices['pooled' if arm=='pooled' else r['source']['dynamic']]['cell'])][r['key']] for r in rr}
            for dynamic in ('all',*DYNAMICS):
                subset=rr if dynamic=='all' else [r for r in rr if r['source']['dynamic']==dynamic]
                summary.append(dict(family=fam,arm=arm,dynamic=dynamic,clips=len(subset),score=score(subset,mm)))
            paired=[]
            for group in triples(rr):
                pp,ff=(mm[group[d]['key']] for d in ('pp','ff'))
                paired.append(dict(key=group['mf']['key'],reference=100*(ff['referenceUpperShare']-pp['referenceUpperShare']),model=100*(ff['upperShare']-pp['upperShare'])))
            contrasts.append(dict(family=fam,arm=arm,groups=len(paired),medianReference=float(np.median([r['reference'] for r in paired])),medianModel=float(np.median([r['model'] for r in paired])),medianAbsoluteError=float(np.median([abs(r['reference']-r['model']) for r in paired])),rows=paired))
        print('Evaluated',fam,[s for s in summary if s['family']==fam and s['dynamic']=='all'],flush=True)
    save(out/'evaluation.json',dict(summary=summary,contrasts=contrasts,details=details,renders=probe.calls));auditions(out,p,frozen,probe)
    protocol(out);save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file()})

def auditions(out,p,frozen,probe):
    import soundfile as sf
    class Tiny(SourceResponseConfig):
        def get_block_options(self):return BlockOptions(137)
        def get_bowed_interpretation_options(self):return BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat(),performance_mode=PerformanceMode.NON_EXPRESSIVE)
    parent=Path(p['parent']);rows={r['key']:r for r in read(parent/'samples.json')['rows']};inventory=read(parent/'protocol.json')['inventory'];folder=out/'auditions';folder.mkdir();reports=[]
    for fam,groups in p['auditions'].items():
        choices=frozen['selections'][fam]
        for register,keys in zip(('low','middle','high'),groups):
            clips=[];levels=[];diagnostics=[]
            for arm in ('reference','baseline','pooled','independent'):
                for dyn in DYNAMICS:
                    r=rows[keys[dyn]]
                    if arm=='reference':y,_=load(r['source'],inventory[r['key']])
                    else:
                        i=0 if arm=='baseline' else choices['pooled' if arm=='pooled' else dyn]['cell'];m=SourceResponseModel.parse(canonical_json(p['candidates'][fam][i]));y=probe.render(r,m,36000)
                        if register=='middle':
                            d,_=probe.resolved(r,m);authored=(replace(probe_note(r['source']),bends=(BendPoint(0,r['pitchCorrectionSemitones']),)),)
                            np.testing.assert_array_equal(y,studio_replay(d,authored,36000,Tiny,folder));np.testing.assert_array_equal(y,probe.render(r,SourceResponseModel.parse(canonical_json(m.payload())),36000))
                        ref,_=load(r['source'],inventory[r['key']]);diagnostics.append(dict(arm=arm,dynamic=dyn,timbre=probe.analyzer.compare(ref,y[:24000],(min(r['preprocessing']['pitch_windows']),max(r['preprocessing']['pitch_windows'])),r['preprocessing']['f0'])))
                    matched,gain=rms_match(y);clips.append(matched);levels.append(dict(arm=arm,dynamic=dyn,gain=gain,rawSustainedRms=.08/gain,tailPeak=float(abs(matched[-240:]).max())))
            headroom=min(1.,.9/max(float(abs(x).max()) for x in clips));audio=np.concatenate([part for x in clips for part in (x*headroom,np.zeros(6000))]);assert abs(audio).max()<=.9000001
            sf.write(folder/f'{fam}-{register}.wav',audio,24000,subtype='PCM_24');reports.append(dict(family=fam,register=register,keys=keys,levels=levels,headroom=headroom,diagnostics=diagnostics))
    save(folder/'report.json',dict(tracks=reports,blockReplay='Every model/dynamic at middle pitch: native137frame studio exports and JSONreload exactly equal. RMS target.08 over.15-.9s before commonheadroom.'))

def audit(out):
    p=protocol(out,False)
    with zipfile.ZipFile(out/'source.zip') as z:
        for path,h in p['code'].items():assert sha256(z.read(path)).hexdigest()==h
    for path,h in read(out/'complete.json').items():assert digest(out/path)==h
    print('Verified',out)

def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    s=sub.add_parser('register');s.add_argument('parent',type=Path);s.add_argument('out',type=Path)
    for name in ('fit','evaluate','audit'):sub.add_parser(name).add_argument('out',type=Path)
    s=sub.add_parser('report');s.add_argument('study',type=Path);s.add_argument('out',type=Path)
    s=sub.add_parser('movement');s.add_argument('study',type=Path);s.add_argument('out',type=Path)
    sub.add_parser('movement-audit').add_argument('out',type=Path)
    a=parser.parse_args()
    if a.command=='movement':
        from scripts.bowed_movement_comparison import run
        run(a.study,a.out)
    elif a.command=='movement-audit':
        from scripts.bowed_movement_comparison import verify
        verify(a.out)
    elif a.command=='report':
        from scripts.bowed_dynamic_layers_report import run
        run(a.study,a.out)
    elif a.command=='register':register(a.parent,a.out)
    else:globals()[a.command](a.out)
if __name__=='__main__':main()
