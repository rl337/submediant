"""Registered three-stage, performance-conditioned Luthier experiments."""
import argparse
from dataclasses import replace,asdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import zipfile
import numpy as np
from pyiv import get_injector
from scripts import bowed_matched_analysis as matched
from scripts import bowed_source_response_study as source
from scripts import bowed_texture_study as texture
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_bowed import ResearchBowedModel,ResearchResponse,ResearchFactory,ResearchRuntimeConfig
from submediant.bowed_source_response import SourceResponseModel,SourceResponse
from submediant.bowed_pulse import PulseEnvelope,PulseResponse
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_resonance_diagnostics import ResonanceAnalyzer
from submediant.bowed_texture_fit import TextureObjective,aggregate
from submediant.bowed_physics import definition
from submediant.reference_energy_bands import ReferenceSpectrum,canonical
from submediant.instrument_description import canonical_json
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.audio_component import BlockOptions
read=source.read
ROOT=Path(__file__).resolve().parents[1]
DYNAMICS=('pp','mf','ff')

class ExperimentConfig(source.SourceStudyConfig):
    def get_contact_factory_class(self):return ResearchFactory
    def configure(self):
        super().configure();self.register(PulseEnvelope,PulseEnvelope,singleton=True)

class TextureExperimentConfig(texture.TextureStudyConfig):
    def get_contact_factory_class(self):return ResearchFactory
    def configure(self):
        super().configure()
        from submediant.bowed_dsp import HarmonicSourceFactory
        self.register(HarmonicSourceFactory,ResearchFactory,singleton=True)
        self.register(PulseEnvelope,PulseEnvelope,singleton=True)

class Probe(matched.MatchedProbe):
    limit=6000
    def render(self,*args,**kwargs):
        if self.calls>=self.limit:raise ValueError('Registered native render budget exhausted')
        return super().render(*args,**kwargs)
    def resolved(self,row,m):
        from submediant.component_model import identity
        d,notes=super().resolved(row,m);signature=identity(notes)
        if row['key'] in self.signatures and self.signatures[row['key']]!=signature:raise ValueError('Candidate changed performance controls')
        self.signatures[row['key']]=signature
        return d,notes
    def __init__(self,controls):
        super().__init__(controls);self.signatures={}
        self.inj=get_injector(ExperimentConfig());self.analyzer=self.inj.inject(ResonanceAnalyzer);self.factory=self.inj.inject(BowedInstrumentFactory)

def model(raw):return ResearchBowedModel.parse(canonical_json(raw))
def wrap(raw):return ResearchBowedModel.from_source(SourceResponseModel.parse(canonical_json(raw)))
def pinfiles(folder):return {str(p.relative_to(folder)):digest(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='complete.json'}
def register(parent,texture_parent,out):
    if out.exists():raise ValueError('Use new experiment output')
    parent=parent.resolve();texture_parent=texture_parent.resolve();matched.audit(parent);texture.audit(texture_parent)
    p=matched.protocol(parent,False);f=matched.frozen(parent)
    candidates={};incumbents={}
    for fam in p['candidates']:
        candidates[fam]={}
        for src in ('iowa','tinysol'):
            base=wrap(p['candidates'][fam][p['sourceIds'][fam][0]])
            broad=wrap(f[fam][src]['sourceOnly']['model'])
            candidates[fam][src]=[base.payload(),broad.payload()]+[replace(base,research=ResearchResponse(notch_floor=floor,notch_mix=mix)).payload() for floor,mix in product((.08,.16,.24),(.25,.5,1.))]
        incumbents[fam]={d:wrap(f[fam]['layers'][d]['model'] if fam=='cello' else p['candidates'][fam][p['old'][fam]['layers'][d]]).payload() for d in DYNAMICS}
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    tp=texture.protocol(texture_parent,False)
    responses=[asdict(ResearchResponse())]
    for color in (-4.,0.,4.,8.):
        if color:responses.append(asdict(ResearchResponse(color=color)))
        for gain,rate in product((.2,.35,.5),(40.,80.,120.,160.,200.)):
            responses.append(asdict(ResearchResponse(color=color,clone_gain=gain,rate_hz=rate)))
    save(out/'protocol.json',dict(format='submediant.luthier-bowed-experiments',version=1,parent=str(parent),textureParent=str(texture_parent),
        inputs={str(path):digest(path) for path in [*(parent/n for n in ('complete.json','protocol.json','controls-complete.json','frozen.json')),*(texture_parent/n for n in ('complete.json','protocol.json'))]},code={n:sha256(b).hexdigest() for n,b in files.items()},sourceZipHash=digest(out/'source.zip'),
        auditions=p['auditions'],localCandidates=candidates,incumbents=incumbents,textureResponses=responses,rolloffs=[round(.6+i*.1,3) for i in range(13)],train=p['train'],evaluation=p['evaluation'],renderCap=14000,stageCaps=dict(localFit=3000,localEvaluation=1400,dynamicFit=3000,dynamicEvaluation=600,textureFit=210,textureEvaluation=30),
        selection=dict(local='Minimize inherited harmonic Hellinger among local candidates and baseline with fine-spectrum loss no worse baseline; broad incumbent independent comparator.',dynamic='luthier-fine-shape-contrast-v1: minimize stratum-weighted full-spectrum squared Hellinger among bundles with per-triplet mean squared ff-pp upper-share contrast error and shape loss no worse exact incumbent. Strict ordered ties. Above4.5F0 uses each qualified note pitch. Retain exact incumbent otherwise.',texture='Existing frozen per-window conditional texture objective and harmonic/low-bite guards; neutral feasible. Independent per recording; all families frozen before validation.'),
        controls='Inherited frozen reference AM/pitch/fallbacks; same resolved notes across candidates. Native pressure and AM unchanged by texture response; contact proxy is not force. Flat counterfactuals retained in parent.',
        dynamicPartition='One reference-only pooled mean normalized spectrum schema per complete triplet for cross-dynamic percentile diagnostics; fitting uses full fine spectrum, not separately fitted band shares.',
        textureControls='Constant comparator amplitude is reference boosted-gate RMS over valid bowed-note intervals, corrected for the common edge RMS; no error-derived fitting. Neutral, color-only, pulse-only, combined; selected constant-proxy and mean-cycle controls. Independent original URMP seed, not a transfer of Iowa/Tiny selections.',
        limits=['Previously examined development material; not fresh holdout confirmation.','URMP note-group splits within recordings, not independent recording validation.','No physical bow pressure identification or known specimen dimensions.','No instrument promotion. Increased local source energy and pulse gain reported separately.'],licensing=p['licensing']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered Luthier experiments',out,flush=True)

def protocol(out,live=True):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    for n,h in p['inputs'].items():
        if digest(Path(n))!=h:raise ValueError('Parent changed '+n)
    if digest(out/'source.zip')!=p['sourceZipHash']:raise ValueError('Archive changed')
    if live:
        for n,h in p['code'].items():
            if digest(ROOT/n)!=h:raise ValueError('Source changed '+n)
    return p

def setup(out):
    p=protocol(out);mp=matched.protocol(Path(p['parent']),False);controls=matched.control_data(Path(p['parent']));parent=Path(mp['parent'])
    rows=read(parent/'samples.json')['rows'];return p,parent,rows,Probe(controls)

def measurement(probe,row,m,parent):
    y=probe.render(row,m);t=source.target(parent,row);q=probe.analyzer.mean_spectrum(y);v=matched.metric(probe,row,q,t)
    v['fineLoss']=(v['fineShapeErrorPercent']/100)**2/2
    v['peak']=float(abs(y).max());v['wavePower']=float(np.mean(y*y))
    return v,q,y

def average(rows,metrics,key):
    weights=source.weights([r['source'] for r in rows]);return float(np.dot(weights,[metrics[r['key']][key] for r in rows]))

def local_fit(out):
    p,parent,rows,probe=setup(out);folder=out/'local';folder.mkdir();selections={};probe.limit=p['stageCaps']['localFit']
    for fam,groups in p['localCandidates'].items():
        selections[fam]={}
        for src,payloads in groups.items():
            rr=[r for r in rows if r['key'] in p['train'] and r['source']['family']==fam and r['source']['source']==src];trials=[]
            for i,raw in enumerate(payloads):
                mm={r['key']:measurement(probe,r,model(raw),parent)[0] for r in rr}
                trials.append(dict(cell=i,harmonic=source.score(rr,mm),fineLoss=average(rr,mm,'fineLoss'),rows=mm))
            base=trials[0];eligible=[v for v in trials if v['cell']!=1 and v['fineLoss']<=base['fineLoss']+1e-15]
            best=min(eligible,key=lambda v:v['harmonic']);selections[fam][src]=dict(cell=best['cell'],model=payloads[best['cell']],training={k:v for k,v in best.items() if k!='rows'})
            save(folder/f'{fam}-{src}-training.json',trials)
            print('Local fit',fam,src,'selected',best['cell'],'harmonic',best['harmonic'],'renders',probe.calls,flush=True)
    save(folder/'frozen.json',selections);save(folder/'fit-complete.json',dict(files=pinfiles(folder),renders=probe.calls));protocol(out)

def load_freeze(folder):
    manifest=read(folder/'fit-complete.json')
    for n,h in manifest['files'].items():
        if digest(folder/n)!=h:raise ValueError('Fit artifact changed '+n)
    return read(folder/'frozen.json')

def spectrum(power,key):
    proto=canonical(dict(id='luthier-sustained-8192-v1',sampleRate=24000,windowFrames=8192,hopFrames=2048,startFrame=4800,stopFrame=21600,window='symmetric Hann',demean=True,oneSided=True))
    return ReferenceSpectrum(power,proto,sha256(power.astype('<f8').tobytes()).hexdigest(),canonical(dict(key=key)),window_frames=8192)

def percentile(probe,power,reference,key,schema=None):
    return probe.analyzer.bands.compare_spectra(spectrum(reference,key),spectrum(power,'native'),schema)


def local_evaluate(out):
    p,parent,rows,probe=setup(out);folder=out/'local'
    if (folder/'complete.json').exists():raise ValueError('Preserve completed evaluation')
    f=load_freeze(folder);records=[];probe.limit=p['stageCaps']['localEvaluation']
    for r in rows:
        if r['key'] not in p['evaluation']:continue
        fam=r['source']['family'];src=r['source']['source'];arms={'baseline':p['localCandidates'][fam][src][0],'broad':p['localCandidates'][fam][src][1],'local':f[fam][src]['model']};result={}
        for name,raw in arms.items():
            v,q,y=measurement(probe,r,model(raw),parent);v['percentile']=percentile(probe,q,source.target(parent,r)[0],r['key']);result[name]=v
        records.append(dict(key=r['key'],family=fam,source=src,clean=source.clean(r),arms=result))
    save(folder/'evaluation.json',records);save(folder/'complete.json',pinfiles(folder));print('Local evaluation complete',probe.calls,flush=True)

def bundle_metrics(triplets,metrics,ids):
    # Each complete triplet contributes one signed pp-to-ff contrast error.
    errors=[]
    for g in triplets:
        pp=metrics['pp'][ids[0]][g['pp']['key']];ff=metrics['ff'][ids[2]][g['ff']['key']]
        errors.append(((ff['upperShare']-pp['upperShare'])-(ff['referenceUpperShare']-pp['referenceUpperShare']))**2)
    return float(np.mean(errors))

def pareto_indices(rows):
    frontier=[];best=float('inf')
    for i in sorted(range(len(rows)),key=lambda i:(rows[i]['fineLoss'],rows[i]['contrastMse'],i)):
        if rows[i]['contrastMse']<best:
            frontier.append(i);best=rows[i]['contrastMse']
    return frontier

def dynamic_fit(out):
    p,parent,rows,probe=setup(out);local=load_freeze(out/'local');folder=out/'dynamic';folder.mkdir();frozen={};probe.limit=p['stageCaps']['dynamicFit']
    for fam in p['incumbents']:
        rr=[r for r in rows if r['key'] in p['train'] and r['source']['family']==fam and r['source']['source']=='tinysol'];triplets=source.triples(rr);grids={};metrics={};scores={}
        for d in DYNAMICS:
            incumbent=model(p['incumbents'][fam][d]);seed=model(local[fam]['tinysol']['model']);seed=replace(seed,damping=incumbent.damping,response=SourceResponse())
            candidates=[incumbent]+[replace(seed,rolloff=rolloff) for rolloff in sorted(set(p['rolloffs']+[incumbent.rolloff]))]
            grids[d]=[m.payload() for m in candidates];rd=[r for r in rr if r['source']['dynamic']==d]
            metrics[d]=[{r['key']:measurement(probe,r,m,parent)[0] for r in rd} for m in candidates]
            scores[d]=[average(rd,mm,'fineLoss') for mm in metrics[d]]
        trials=[]
        for ids in product(*(range(len(grids[d])) for d in DYNAMICS)):
            trials.append(dict(cells=list(ids),fineLoss=float(np.mean([scores[d][i] for d,i in zip(DYNAMICS,ids)])),contrastMse=bundle_metrics(triplets,metrics,ids)))
        baseline=trials[0];eligible=[v for v in trials if v['fineLoss']<=baseline['fineLoss']+1e-15 and v['contrastMse']<=baseline['contrastMse']+1e-15]
        best=min(eligible,key=lambda v:v['fineLoss']);selected={d:grids[d][i] for d,i in zip(DYNAMICS,best['cells'])}
        save(folder/f'{fam}-training.json',dict(grids=grids,metrics=metrics,trials=trials,pareto=pareto_indices(trials),baseline=baseline,selected=best))
        frozen[fam]=dict(models=selected,training=best,baseline=baseline)
        print('Dynamic fit',fam,best,'renders',probe.calls,flush=True)
    save(folder/'frozen.json',frozen);save(folder/'fit-complete.json',dict(files=pinfiles(folder),renders=probe.calls));protocol(out)

def dynamic_evaluate(out):
    p,parent,rows,probe=setup(out);folder=out/'dynamic'
    if (folder/'complete.json').exists():raise ValueError('Preserve completed evaluation')
    f=load_freeze(folder);records=[];probe.limit=p['stageCaps']['dynamicEvaluation'];metrics={fam:{arm:{} for arm in ('incumbent','selected')} for fam in f}
    rr=[r for r in rows if r['key'] in p['evaluation'] and r['source']['source']=='tinysol' and source.clean(r)]
    audition_keys={key for groups in p['auditions'].values() for group in groups for key in group.values()};audio={}
    schemas={}
    for g in source.triples(rr):
        powers=[source.target(parent,g[d])[0] for d in DYNAMICS]
        pooled=np.mean([q/q.sum() for q in powers],axis=0)
        schema=probe.analyzer.bands.fit_spectrum(spectrum(pooled,'pooled-triplet:'+','.join(g[d]['key'] for d in DYNAMICS)))
        for d in DYNAMICS:schemas[g[d]['key']]=schema
    for r in rr:
        fam=r['source']['family'];d=r['source']['dynamic'];result={}
        for arm,raw in (('incumbent',p['incumbents'][fam][d]),('selected',f[fam]['models'][d])):
            v,q,y=measurement(probe,r,model(raw),parent);v['percentile']=percentile(probe,q,source.target(parent,r)[0],r['key'],schemas.get(r['key']));result[arm]=v;metrics[fam][arm][r['key']]=v
            if r['key'] in audition_keys:audio[(r['key'],arm)]=y
        records.append(dict(key=r['key'],family=fam,dynamic=d,arms=result))
    contrasts={}
    for fam in f:
        tr=source.triples([r for r in rr if r['source']['family']==fam]);contrasts[fam]={}
        for arm,mm in metrics[fam].items():
            values=[((mm[g['ff']['key']]['upperShare']-mm[g['pp']['key']]['upperShare'])-(mm[g['ff']['key']]['referenceUpperShare']-mm[g['pp']['key']]['referenceUpperShare']))**2 for g in tr]
            contrasts[fam][arm]=dict(triplets=len(tr),contrastMse=float(np.mean(values)))
    dynamic_auditions(folder,p,parent,rows,audio)
    save(folder/'evaluation.json',dict(rows=records,contrasts=contrasts));save(folder/'complete.json',pinfiles(folder));print('Dynamic evaluation complete',probe.calls,flush=True)

def dynamic_auditions(folder,p,parent,rows,audio):
    import soundfile as sf
    bykey={r['key']:r for r in rows};inv=read(parent/'protocol.json')['inventory'];dest=folder/'auditions';dest.mkdir();manifest=[]
    for fam,groups in p['auditions'].items():
        for position,g in zip(('low','middle','high'),groups):
            waves={arm:[] for arm in ('reference','incumbent','selected')}
            for d in DYNAMICS:
                row=bykey[g[d]];x,_=source.load(row['source'],inv[row['key']])
                for arm in waves:waves[arm].extend([x if arm=='reference' else audio[(row['key'],arm)],np.zeros(6000)])
            waves={arm:np.concatenate(parts) for arm,parts in waves.items()};ref_power=float(np.mean(waves['reference']**2))
            gains={arm:float(np.sqrt(ref_power/max(float(np.mean(y*y)),1e-30))) for arm,y in waves.items()}
            common=min(1.,.9/max(abs(y).max() for y in waves.values()));level_headroom=min(1.,.9/max(abs(y*gains[arm]).max() for arm,y in waves.items()))
            for label,scale in (('common',{a:common for a in waves}),('level-matched',{a:gains[a]*level_headroom for a in waves})):
                sf.write(dest/f'{fam}-{position}-{label}.wav',np.concatenate([v for arm,y in waves.items() for v in (y*scale[arm],np.zeros(12000))]),24000,subtype='PCM_24')
            manifest.append(dict(family=fam,position=position,keys=g,order=list(waves),withinArm=list(DYNAMICS),commonGain=common,tripletGains=gains,levelMatchedHeadroom=level_headroom))
    save(dest/'manifest.json',manifest)


def texture_native(ctx,response,inj):
    seed=SourceResponseModel.from_contact(ctx['seed'],SourceResponse());m=ResearchBowedModel.from_source(seed,response)
    y=inj.inject(BowedInstrumentFactory).create(definition(m)).process(ctx['resolved'],{},ctx['frames']).outputs['out']*ctx['gain']
    return m,y

def texture_fit(out):
    p=protocol(out);parent=texture.protocol(Path(p['textureParent']),False);folder=out/'texture';folder.mkdir();inj=get_injector(TextureExperimentConfig());objective=inj.inject(TextureObjective);frozen={};calls=0
    for track in parent['tracks']:
        fam=track['family'];ctx=texture.context(track,inj);prepared=texture.targets(track,'fit',objective);baseline=aggregate(texture.waveform_scores(ctx['tagged'],prepared,objective));trials=[]
        for i,raw in enumerate(p['textureResponses']):
            if i%8==0:print('Texture candidate',fam,i,'/',len(p['textureResponses']),flush=True)
            if calls>=p['stageCaps']['textureFit']-9:raise ValueError('Texture budget exhausted')
            m,y=texture_native(ctx,ResearchResponse(**raw),inj);calls+=1
            if i==0:np.testing.assert_array_equal(y,ctx['tagged'])
            summary=aggregate(texture.waveform_scores(y,prepared,objective));trials.append(dict(cell=i,response=raw,summary=summary,guard=texture.guarded(summary,baseline),peak=float(abs(y).max()),power=float(np.mean(y*y))))
        best=min((v for v in trials if v['guard']),key=lambda v:v['summary']['loss'])
        save(folder/f'{fam}-training.json',trials);frozen[fam]=best
        print('Texture fit',fam,best['response'],'loss',best['summary']['loss'],flush=True)
    save(folder/'frozen.json',frozen);save(folder/'fit-complete.json',dict(files=pinfiles(folder),renders=calls));protocol(out)

def texture_evaluate(out):
    import soundfile as sf
    p=protocol(out);parent=texture.protocol(Path(p['textureParent']),False);folder=out/'texture';f=load_freeze(folder);inj=get_injector(TextureExperimentConfig());objective=inj.inject(TextureObjective);analyzer=inj.inject(InstrumentTimbreAnalyzer);reports=[]
    for track in parent['tracks']:
        fam=track['family'];ctx=texture.context(track,inj);prepared=texture.targets(track,'validation',objective);response=ResearchResponse(**f[fam]['response']);env=inj.inject(PulseEnvelope)
        gates=np.concatenate([env.gate(n,np.arange(n.start_frame,n.end_frame),PulseResponse(gate_boost=3)) for n in ctx['resolved']]);
        from submediant.bowed_continuity import smoothstep
        edges=np.concatenate([smoothstep((np.arange(n.start_frame,n.end_frame)-n.gesture.start)/120)*smoothstep((n.gesture.stop-np.arange(n.start_frame,n.end_frame))/120) for n in ctx['resolved']])
        constant=float(np.sqrt(np.mean(gates*gates)/max(float(np.mean(edges*edges)),1e-30)))
        np.testing.assert_allclose(np.mean((constant*edges)**2),np.mean(gates*gates),rtol=1e-12,atol=1e-16)
        variants={'neutral':ResearchResponse(),'selected':response,'constant-proxy':replace(response,constant_proxy=constant),'mean-cycle':replace(response,steady=True)};results={};waves={}
        for name,res in variants.items():
            m,y=texture_native(ctx,res,inj);waves[name]=y;summary=aggregate(texture.waveform_scores(y,prepared,objective));diags=[]
            for item in prepared:
                row=item['row'];diags.append(dict(id=row['id'],stratum=row['stratum'],diagnostics=analyzer.compare_steady(item['audio'],y[row['start_frame']:row['stop_frame']],sample_rate=24000,fundamental_hz=row['hz'])))
            results[name]=dict(summary=summary,peak=float(abs(y).max()),power=float(np.mean(y*y)),diagnostics=diags)
            if name=='selected':
                from scripts.urmp_phrase_study import studio_replay
                class Tiny(ResearchRuntimeConfig):
                    def get_block_options(self):return BlockOptions(137)
                replay=studio_replay(definition(m),ctx['notes'],ctx['frames'],Tiny,folder)*ctx['gain']
                np.testing.assert_array_equal(y,replay)
                parsed=ResearchBowedModel.parse(canonical_json(m.payload()));assert parsed==m
        ref,rate=sf.read(track['reference']);assert rate==24000;lo=track['start_frame'];hi=track['stop_frame'];parts={'reference':ref,**{name:y[lo:hi] for name,y in waves.items()}};gain=min(1.,.9/max(abs(y).max() for y in parts.values()))
        dest=folder/fam;dest.mkdir();order=['reference','neutral','selected','constant-proxy','mean-cycle']
        sf.write(dest/'comparison.wav',np.concatenate([v for name in order for v in (parts[name]*gain,np.zeros(12000))]),24000,subtype='PCM_24')
        reports.append(dict(family=fam,results=results,order=order,commonGain=float(gain),constantProxy=constant,eventGateRms=float(np.sqrt(np.mean(gates*gates))),constantGateRms=float(np.sqrt(np.mean((constant*edges)**2))),selected=f[fam]));print('Texture validation',fam,{n:v['summary']['loss'] for n,v in results.items()},flush=True)
    save(folder/'evaluation.json',reports);save(folder/'complete.json',pinfiles(folder));protocol(out)

def report(out):
    p=protocol(out,False);summary={}
    for stage in ('local','dynamic','texture'):
        folder=out/stage
        for name,h in read(folder/'complete.json').items():
            if digest(folder/name)!=h:raise ValueError('Artifact changed')
    local=read(out/'local/evaluation.json');dynamic=read(out/'dynamic/evaluation.json');tex=read(out/'texture/evaluation.json')
    for fam in p['incumbents']:
        summary[fam]=dict(local={},dynamic={},texture={})
        for src in ('iowa','tinysol'):
            rows=[r for r in local if r['family']==fam and r['source']==src and r['clean']]
            summary[fam]['local'][src]={arm:dict(n=len(rows),medianHarmonic=float(np.median([r['arms'][arm]['score'] for r in rows])),medianFine=float(np.median([100*np.sqrt(r['arms'][arm]['fineLoss']) for r in rows]))) for arm in ('baseline','broad','local')}
        rows=[r for r in dynamic['rows'] if r['family']==fam]
        summary[fam]['dynamic']={arm:dict(n=len(rows),medianFine=float(np.median([100*np.sqrt(r['arms'][arm]['fineLoss']) for r in rows])),**dynamic['contrasts'][fam][arm]) for arm in ('incumbent','selected')}
        track=next(t for t in tex if t['family']==fam);summary[fam]['texture']={arm:dict(loss=v['summary']['loss'],power=v['power']) for arm,v in track['results'].items()}
    save(out/'summary.json',dict(results=summary,limits=p['limits']));save(out/'complete.json',pinfiles(out));print(__import__('json').dumps(summary,indent=2),flush=True)

def audit(out):
    protocol(out,False)
    for n,h in read(out/'complete.json').items():
        if digest(out/n)!=h:raise ValueError('Artifact changed '+n)
    print('Verified Luthier experiments',out)

def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    reg=sub.add_parser('register');reg.add_argument('parent',type=Path);reg.add_argument('texture_parent',type=Path);reg.add_argument('out',type=Path)
    for name in ('local-fit','local-evaluate','dynamic-fit','dynamic-evaluate','texture-fit','texture-evaluate','report','audit','run'):
        sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.texture_parent,a.out)
    elif a.action=='local-fit':local_fit(a.out)
    elif a.action=='local-evaluate':local_evaluate(a.out)
    elif a.action=='dynamic-fit':dynamic_fit(a.out)
    elif a.action=='dynamic-evaluate':dynamic_evaluate(a.out)
    elif a.action=='texture-fit':texture_fit(a.out)
    elif a.action=='texture-evaluate':texture_evaluate(a.out)
    elif a.action=='report':report(a.out)
    elif a.action=='audit':audit(a.out)
    else:
        local_fit(a.out);dynamic_fit(a.out);texture_fit(a.out)
        local_evaluate(a.out);dynamic_evaluate(a.out);texture_evaluate(a.out);report(a.out);audit(a.out)
