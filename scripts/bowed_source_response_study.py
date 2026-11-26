"""Independent source-coupling/dynamic factorial; body and observations frozen."""
import argparse,json,zipfile,time
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from collections import defaultdict
import numpy as np
from pyiv import get_injector
from scripts.bowed_contact_study import ContactStudyConfig
from scripts.bowed_resonance_study import audit as audit_parent
from scripts.expanded_bowed_study import load,probe_note,weights
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.bowed_source_response import SourceResponse,SourceResponseModel,SourceResponseFactory,SourceResponseConfig
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_resonance_diagnostics import ResonanceConfig,ResonanceAnalyzer
from submediant.bowed_physics import definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedPerformer,BowedInterpretationOptions
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.performance_model import BendPoint
from submediant.phrase_directions import BeatClock,PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json

MIXES=(0.,.25,.5,1.)
SLOPES=(0.,.5,1.,1.5,2.)
CELLS=tuple((a,k) for a in MIXES for k in SLOPES)
class SourceStudyConfig(ResonanceConfig,ContactStudyConfig):
    def get_contact_factory_class(self):return SourceResponseFactory

def read(p):return json.loads(p.read_text())
def clean(r):return r['source']['source']=='iowa' or r['source'].get('source_metadata',{}).get('Needed digital retuning')=='FALSE'
def groupkey(r):
    s=r['source'];m=s.get('source_metadata',{})
    return (s['family'],s['pitch'],s['physical_string'],m.get('Instance ID'),m.get('Technique (abbr.)'),m.get('Needed digital retuning'))
def triples(rows):
    groups=defaultdict(dict)
    for r in rows:
        if r['source']['source']=='tinysol' and clean(r):
            key=groupkey(r);d=r['source']['dynamic'];assert d not in groups[key];groups[key][d]=r
    return [v for v in groups.values() if set(v)=={'pp','mf','ff'}]

def register(parent,out):
    if out.exists():raise ValueError('Use new experiment directory')
    parent=parent.resolve();audit_parent(parent);base=read(parent/'protocol.json');rows=read(parent/'samples.json')['rows']
    tiny=triples([r for r in rows if r['source']['role']=='train']);train={r['key'] for arms in tiny for r in arms.values()}
    train|={r['key'] for r in rows if r['source']['source']=='iowa' and r['source']['role']=='train'}
    evaluation={r['key'] for r in rows if r['source']['role']!='train'}
    for fam in base['seeds']:
        assert not {r['source']['pitch'] for r in rows if r['source']['family']==fam and r['key'] in train}&{r['source']['pitch'] for r in rows if r['source']['family']==fam and r['key'] in evaluation}
    candidates={}
    for fam,seed in base['seeds'].items():
        model=parse_contact_candidate(canonical_json(seed));candidates[fam]=[SourceResponseModel.from_contact(model,SourceResponse(a,k)).payload() for a,k in CELLS]
    auditions={}
    for fam in base['seeds']:
        groups=sorted([g for g in triples([r for r in rows if r['source']['role']=='evaluation']) if g['mf']['source']['family']==fam],key=lambda g:(g['mf']['source']['pitch'],g['mf']['source']['physical_string']))
        assert groups;auditions[fam]={d:r['key'] for d,r in groups[len(groups)//2].items()}
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    save(out/'protocol.json',dict(parent=str(parent),inputs={str(parent/n):digest(parent/n) for n in ('complete.json','protocol.json','samples.json','samples-complete.json')},
        code_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),cells=CELLS,candidates=candidates,trainKeys=sorted(train),evaluationKeys=sorted(evaluation),auditions=auditions,
        objective='Version1: reference-only paired-pitch harmonic masks H1–H16 plus all unassigned energy, mean8192 Hann powers. Minimize stratum-weighted squared Hellinger; report100sqrt(weighted mean). Full DC–Nyquist; no fitting gain or aligned waveform error.',
        weights='Independently per family/source: equal dynamics,physical string,pitch,repeat. Tiny train only complete unprocessed pp/mf/ff groups. Source-only,dynamic-only,joint share exact same Tiny rows/weights. Iowa ff only,k=0.',
        selection='Strict minimum in predeclared cell order, baseline first. All families/sources freeze before evaluation. Development/evaluation pitches are disjoint from selection, but previously examined and hypothesis-informed, not fresh validation.',
        mechanism='Amplitude-notch ablation sqrt((1-a)*sin²+a), old sign preserved; exactzero positivephase. Effective spectral exponent r0-k*(velocity-.6), bounded over velocity0..1. Neither is a solved friction law; no calibrated force inference.',
        fixed='Inherited body modes/gain,contact noise,damping,footprint,bowfraction,performance timing andobservedF0. pp/mf/ff proxy velocities.35/.6/.8; automatic expression disabled. Note-dynamic law only, not within-note pressure.',
        renderCap=10000,licensing=base['licensing'],limitations=base['limits']))
    save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    print('Registered',len(train),'training clips;',len(evaluation),'nontraining clips;20cells;auditions frozen',flush=True)

def protocol(out,code=True):
    p=read(out/'protocol.json');assert digest(out/'protocol.json')==read(out/'registered.json')['protocol_sha256']
    for path,h in p['inputs'].items():assert digest(Path(path))==h
    if code:
        audit_parent(Path(p['parent']))
        root=Path(__file__).resolve().parents[1]
        for path,h in p['code_sha256'].items():assert digest(root/path)==h,'Source changed '+path
    return p

class NativeProbe:
    def __init__(self):
        self.inj=get_injector(SourceStudyConfig());self.analyzer=self.inj.inject(ResonanceAnalyzer);self.factory=self.inj.inject(BowedInstrumentFactory);self.calls=0
        self.performer=BowedPerformer(BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat(),performance_mode=PerformanceMode.NON_EXPRESSIVE))
    def resolved(self,r,m):
        d=definition(m);note=replace(probe_note(r['source']),bends=(BendPoint(0,r['pitchCorrectionSemitones']),))
        return d,self.performer.resolve(d,(note,),(),BeatClock(120))
    def render(self,r,m,frames=24000):
        d,notes=self.resolved(r,m);self.calls+=1
        return self.factory.create(d).process(notes,{},frames).outputs['out']

def target(parent,r):
    with np.load(parent/'samples'/f"{r['index']:04d}.npz") as data:p=data['reference'].copy();baseline=data['model'].copy()
    hz=np.fft.rfftfreq(8192,1/24000);f=r['preprocessing']['f0'];lo=min(r['preprocessing']['pitch_windows']+[f]);hi=max(r['preprocessing']['pitch_windows']+[f]);width=2*24000/8192
    masks=np.array([(hz>=h*lo-width)&(hz<=h*hi+width) for h in range(1,17)])
    overlap=masks.sum(axis=0)>1
    for i in range(16):
        if (i+1)*lo-width<=0 or (i+1)*hi+width>=12000 or np.any(masks[i]&overlap):masks[i]=False
    used=masks.any(axis=0);w=np.vstack((masks,~used));assert np.all(w.sum(axis=0)==1)
    return p,baseline,w,w@p/p.sum()
def measure(power,target):
    p,baseline,w,ref=target;pred=w@power/power.sum();distance=.5*float(np.sum((np.sqrt(ref)-np.sqrt(pred))**2))
    rp=p/p.sum();mp=power/power.sum();masks=ResonanceAnalyzer.masks(np.fft.rfftfreq(8192,1/24000),(0,400,1000,1900,3400,6300,12000))
    return dict(loss=distance,score=100*np.sqrt(distance),fineShapeErrorPercent=100*float(np.sqrt(np.sum((np.sqrt(rp)-np.sqrt(mp))**2))),
        fineMissing=float(np.sum(np.maximum(np.sqrt(rp)-np.sqrt(mp),0)**2)),fineExcess=float(np.sum(np.maximum(np.sqrt(mp)-np.sqrt(rp),0)**2)),
        complementShare=float(pred[-1]),referenceComplementShare=float(ref[-1]),sustainedPowerRatio=float(power.sum()/p.sum()),
        absoluteShares=(masks@mp).tolist(),referenceAbsoluteShares=(masks@rp).tolist(),harmonicShares=pred.tolist(),referenceHarmonicShares=ref.tolist())
def score(rows,metrics):
    w=weights([r['source'] for r in rows]);return 100*float(np.sqrt(np.dot(w,[metrics[r['key']]['loss'] for r in rows])))

def fit(out):
    p=protocol(out);parent=Path(p['parent']);all_rows=read(parent/'samples.json')['rows'];rows=[r for r in all_rows if r['key'] in set(p['trainKeys'])]
    probe=NativeProbe();prepared={r['key']:target(parent,r) for r in rows};models={fam:[SourceResponseModel.parse(canonical_json(m)) for m in mm] for fam,mm in p['candidates'].items()};selections={};metrics={};began=time.monotonic()
    for fam in models:
        selections[fam]={};metrics[fam]={}
        for source in ('iowa','tinysol'):
            rr=[r for r in rows if r['source']['family']==fam and r['source']['source']==source];assert rr
            ids=[i for i,(a,k) in enumerate(CELLS) if source=='tinysol' or k==0];results={}
            for i in ids:
                by_key={}
                for r in rr:
                    y=probe.render(r,models[fam][i]);power=probe.analyzer.mean_spectrum(y)
                    if i==0:np.testing.assert_allclose(power,prepared[r['key']][1],rtol=0,atol=1e-22)
                    by_key[r['key']]=measure(power,prepared[r['key']]);assert probe.calls<=p['renderCap']
                results[str(i)]=dict(score=score(rr,by_key),rows=by_key)
                print(fam,source,'cell',i,CELLS[i],'score',round(results[str(i)]['score'],3),'renders',probe.calls,flush=True)
            choices={'baseline':0,'sourceOnly':min((i for i in ids if CELLS[i][1]==0),key=lambda i:results[str(i)]['score'])}
            if source=='tinysol':choices.update(dynamicOnly=min((i for i in ids if CELLS[i][0]==0),key=lambda i:results[str(i)]['score']),joint=min(ids,key=lambda i:results[str(i)]['score']))
            selections[fam][source]={label:dict(cell=i,response=dict(coupling_mix=CELLS[i][0],dynamic_slope=CELLS[i][1]),score=results[str(i)]['score'],model=p['candidates'][fam][i]) for label,i in choices.items()};metrics[fam][source]=results
    save(out/'training.json',dict(results=metrics,renders=probe.calls,seconds=time.monotonic()-began))
    save(out/'frozen.json',dict(selections=selections,training_sha256=digest(out/'training.json'),protocol_sha256=digest(out/'protocol.json')))
    print('All source/family selections frozen',flush=True)

def evaluate(out):
    p=protocol(out);parent=Path(p['parent']);frozen=read(out/'frozen.json');assert frozen['training_sha256']==digest(out/'training.json') and frozen['protocol_sha256']==digest(out/'protocol.json')
    rows=[r for r in read(parent/'samples.json')['rows'] if r['key'] in set(p['evaluationKeys'])];probe=NativeProbe();reports=[];summary=[]
    for fam,arms in frozen['selections'].items():
        rr=[r for r in rows if r['source']['family']==fam];cells=sorted({v['cell'] for arm in arms.values() for v in arm.values()});prepared={r['key']:target(parent,r) for r in rr};family_results={}
        for i in cells:
            m=SourceResponseModel.parse(canonical_json(p['candidates'][fam][i]));by_key={}
            for r in rr:
                y=probe.render(r,m);power=probe.analyzer.mean_spectrum(y)
                if i==0:np.testing.assert_allclose(power,prepared[r['key']][1],rtol=0,atol=1e-22)
                value=measure(power,prepared[r['key']]);hz=np.fft.rfftfreq(8192,1/24000);value['above4p5F0']=float(power[hz>=4.5*r['preprocessing']['f0']].sum()/power.sum());value['referenceAbove4p5F0']=float(prepared[r['key']][0][hz>=4.5*r['preprocessing']['f0']].sum()/prepared[r['key']][0].sum())
                by_key[r['key']]=value
            family_results[str(i)]=by_key;print('Evaluated',fam,'cell',i,'clips',len(rr),flush=True)
        for target_source in ('iowa','tinysol'):
            for processed in (False,True):
                subset=[r for r in rr if r['source']['source']==target_source and (not clean(r))==processed]
                if not subset:continue
                for donor,choices in arms.items():
                    for label,v in choices.items():
                        mm=family_results[str(v['cell'])];ss=dict(family=fam,target=target_source,processed=processed,donor=donor,arm=label,cell=v['cell'],clips=len(subset),score=score(subset,mm),medianFineShapeError=float(np.median([mm[r['key']]['fineShapeErrorPercent'] for r in subset])))
                        summary.append(ss)
                        if not processed and donor==target_source:print('RESULT',ss,flush=True)
        reports.append(dict(family=fam,cells=family_results))
    save(out/'evaluation.json',dict(summary=summary,rows=reports,renders=probe.calls))
    # Matched nontraining dynamic response, same groups across every evaluated cell.
    dynamics=[]
    for fam in frozen['selections']:
        groups=triples([r for r in rows if r['source']['family']==fam]);report=next(r for r in reports if r['family']==fam)
        for label,v in frozen['selections'][fam]['tinysol'].items():
            mm=report['cells'][str(v['cell'])];rd=[];md=[]
            for g in groups:
                pp,ff=mm[g['pp']['key']],mm[g['ff']['key']];rd.append(ff['referenceAbove4p5F0']-pp['referenceAbove4p5F0']);md.append(ff['above4p5F0']-pp['above4p5F0'])
            dynamics.append(dict(family=fam,arm=label,groups=len(groups),referenceDeltaPoints=100*float(np.median(rd)),modelDeltaPoints=100*float(np.median(md)),medianAbsoluteDeltaErrorPoints=100*float(np.median(abs(np.array(md)-rd)))))
    save(out/'dynamics.json',dict(rows=dynamics));audition(out,p,probe,frozen,parent)
    protocol(out);save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file()})
    print('Completed',out,flush=True)

def audition(out,p,probe,frozen,parent):
    import soundfile as sf
    from scripts.urmp_phrase_study import studio_replay
    class Tiny(SourceResponseConfig):
        def get_block_options(self):return BlockOptions(137)
        def get_bowed_interpretation_options(self):return BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat(),performance_mode=PerformanceMode.NON_EXPRESSIVE)
    rows={r['key']:r for r in read(parent/'samples.json')['rows']};inv=read(parent/'protocol.json')['inventory'];folder=out/'auditions';folder.mkdir();reports=[]
    for fam,keys in p['auditions'].items():
        choices=frozen['selections'][fam]['tinysol'];audio={};observations={}
        for dynamic,key in keys.items():
            r=rows[key];x,_=load(r['source'],inv[key]);audio['reference-'+dynamic]=x
            for label in ('baseline','sourceOnly','joint'):
                m=SourceResponseModel.parse(canonical_json(choices[label]['model']));d,notes=probe.resolved(r,m);y=probe.render(r,m,36000)
                if dynamic=='mf':
                    authored=(replace(probe_note(r['source']),bends=(BendPoint(0,r['pitchCorrectionSemitones']),)),)
                    block=studio_replay(d,authored,36000,Tiny,folder);np.testing.assert_array_equal(y,block)
                    reloaded=SourceResponseModel.parse(canonical_json(m.payload()));np.testing.assert_array_equal(y,probe.render(r,reloaded,36000))
                audio[label+'-'+dynamic]=y
            observations[dynamic]=dict(attackAndInterior=probe.analyzer.events(x,audio['joint-'+dynamic][:24000],[(0,2400,'attack'),(3600,21600,'interior')]),
                timbre=probe.analyzer.compare(x,audio['joint-'+dynamic][:24000],(min(r['preprocessing']['pitch_windows']),max(r['preprocessing']['pitch_windows'])),r['preprocessing']['f0']))
        gain=float(np.sqrt(np.mean(audio['reference-mf']**2)/np.mean(audio['baseline-mf'][:24000]**2)))
        for key in audio:
            if not key.startswith('reference'):audio[key]*=gain
        headroom=min(1.,.9/max(float(abs(x).max()) for x in audio.values()));order=[f'{label}-{d}' for label in ('reference','baseline','sourceOnly','joint') for d in ('pp','mf','ff')]
        sf.write(folder/(fam+'.wav'),np.concatenate([part for key in order for part in (audio[key]*headroom,np.zeros(6000))]),24000,subtype='PCM_24')
        reports.append(dict(family=fam,keys=keys,order=order,baselineMfDerivedGain=gain,commonHeadroom=headroom,observations=observations,tail='Reference1s observed clip; native models1.5s include0.5s release. Scores use first1s only.'))
    save(folder/'report.json',dict(tracks=reports,blockReplay='Selected mf models,137-frame blocks,exact parity andfresh JSON reload'))

def audit(out):
    p=protocol(out,False)
    audit_parent(Path(p['parent']))
    for path,h in read(out/'complete.json').items():assert digest(out/path)==h
    with zipfile.ZipFile(out/'source.zip') as z:
        for name,h in p['code_sha256'].items():assert sha256(z.read(name)).hexdigest()==h
    print('Verified completed source-response experiment',out)

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='action',required=True);r=s.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','audit'):r=s.add_parser(name);r.add_argument('output',type=Path)
    r=s.add_parser('report');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    args=a.parse_args(argv)
    if args.action=='register':register(args.parent,args.output)
    elif args.action=='fit':fit(args.output)
    elif args.action=='evaluate':evaluate(args.output)
    elif args.action=='report':
        from scripts.bowed_source_response_report import run
        run(args.study,args.output)
    else:audit(args.output)
if __name__=='__main__':main()
