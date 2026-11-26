"""Registered body-feed cutoff experiment with training-only body-energy controls."""
import argparse,json,zipfile
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import bowed_matched_analysis as matched
from scripts import bowed_source_response_study as source
from scripts import bowed_texture_study as texture
from scripts.luthier_experiments import percentile,spectrum,average
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest,studio_replay
from submediant.luthier_body_feed import BodyFeedOptions,FeedBodyFactory,BodyFeedRuntimeConfig
from submediant.bowed_dsp import BowedBodyFactory,BowedInstrumentFactory
from submediant.bowed_source_response import SourceResponseModel
from submediant.bowed_physics import definition
from submediant.bowed_texture_fit import TextureObjective,TextureFitOptions
from submediant.bowed_resonance_diagnostics import ResonanceAnalyzer
from submediant.instrument_description import canonical_json
from submediant.audio_component import BlockOptions
read=source.read
ROOT=Path(__file__).resolve().parents[1]
ARMS=('1000','2000','4000','8000','bypass','muted')
OPTIONS=(BodyFeedOptions(),BodyFeedOptions(2000),BodyFeedOptions(4000),BodyFeedOptions(8000),BodyFeedOptions(None),BodyFeedOptions(1000,0))
FLOOR=1e-30

class FeedStudyConfig(source.SourceStudyConfig):
    def get_body_feed_options(self):return BodyFeedOptions()
    def configure(self):
        super().configure();self.register_instance(BodyFeedOptions,self.get_body_feed_options())
        self.register(BowedBodyFactory,FeedBodyFactory,singleton=True)
        self.register_instance(TextureFitOptions,TextureFitOptions());self.register(TextureObjective,TextureObjective,singleton=True)

def config(options,runtime=False):
    base=BodyFeedRuntimeConfig if runtime else FeedStudyConfig
    class Selected(base):
        def get_body_feed_options(self):return options
    return Selected

class Probe(matched.MatchedProbe):
    def __init__(self,controls,options):
        super().__init__(controls);self.inj=get_injector(config(options)());self.factory=self.inj.inject(BowedInstrumentFactory);self.analyzer=self.inj.inject(ResonanceAnalyzer)
    def outputs(self,*args,**kwargs):
        if self.calls>=800:raise ValueError('Registered per-arm isolated render cap exhausted')
        return super().outputs(*args,**kwargs)

def pins(folder):return {str(p.relative_to(folder)):digest(p) for p in sorted(folder.rglob('*')) if p.is_file() and p!=folder/'complete.json'}
def parse(raw):return SourceResponseModel.parse(canonical_json(raw))
def register(parent,texture_parent,out):
    if out.exists():raise ValueError('Use a new experiment directory')
    parent=parent.resolve();texture_parent=texture_parent.resolve();matched.audit(parent);texture.audit(texture_parent)
    p=matched.protocol(parent,False);f=matched.frozen(parent);seeds={}
    tracks=texture.protocol(texture_parent,False)['tracks']
    if len(tracks)!=3 or {v['family'] for v in tracks}!={'violin','viola','cello'}:raise ValueError('Registered phrase budget requires exactly three instrument recordings')
    for fam in p['candidates']:
        seeds[fam]=dict(iowa=f[fam]['iowa']['sourceOnly']['model'],tinysol={d:f[fam]['layers'][d]['model'] if fam=='cello' else p['candidates'][fam][p['old'][fam]['layers'][d]] for d in ('pp','mf','ff')})
    if len(p['train'])+len(p['evaluation'])>800:raise ValueError('Isolated corpus exceeds registered per-arm cap')
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    save(out/'protocol.json',dict(version=1,parent=str(parent),textureParent=str(texture_parent),corpus=p['parent'],seeds=seeds,train=p['train'],evaluation=p['evaluation'],auditions=p['auditions'],arms={n:o.payload() for n,o in zip(ARMS,OPTIONS)},
        inputs={str(x/n):digest(x/n) for x,n in ((parent,'complete.json'),(parent,'protocol.json'),(parent,'controls-complete.json'),(parent,'frozen.json'),(texture_parent,'complete.json'),(texture_parent,'protocol.json'))},code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        objective='luthier-body-feed-shape-v1: full-bin normalized squared Hellinger; isolated 8192 Hann sustained mean power 200-900ms, equal dynamics/string/pitch/repeat; URMP full supported 2048/240 windows, equal frozen fit strata then windows. 100sqrt(weightedmeanloss). No log-band objective.',
        primary='Select compensated cutoff on training only, baseline first strict minimum. Independent secondary raw winner. Muted is diagnostic, never selectable. Freeze all groups and URMP recordings before evaluation.',
        compensation='Body branch only: sqrt(weighted mean baseline body power / weighted mean candidate body power), from same registered analysis windows. Baseline=1 exactly. Negligible body<=1e-30 or multiplier>16 => compensated arm unavailable. Muted has no scalar. Per family/source for isolated clips; separately per URMP recording. Never fit gain on evaluation clips.',
        fixed='Source, performance controls, body mode frequencies/gains/T60, geometry, body-gain parameter, contact noise and output gain fixed. Only feed cutoff/bypass and diagnostic body multiplier vary.',
        limits=['Previously examined development recordings, not fresh independent validation.','URMP fit/evaluation windows share performances and resonator state.','No decay inference from cropped sustained clips; no T60 or room-reverb fitting.','Reference AM can contain body/room effects; this is an attack/sustain excitation test.','Unknown physical measurements and recording chain; no promotion.'],licensing=p['licensing'],
        renderCaps=dict(isolatedPerArm=800,urmpNative=100,proofs=36),stop='Fail on changed hashes, unavailable controls, nonfinite spectra, rendering/parity errors or exhausted caps; do not expand the grid.'))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')));print('Registered body feed experiment',flush=True)

def protocol(out,live=True):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    for n,h in p['inputs'].items():
        if digest(Path(n))!=h:raise ValueError('Input changed '+n)
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    if live:
        for n,h in p['code'].items():
            if digest(ROOT/n)!=h:raise ValueError('Source changed '+n)
    return p

def seed(p,row):
    s=row['source'];raw=p['seeds'][s['family']][s['source']]
    return parse(raw[s['dynamic']] if s['source']=='tinysol' else raw)

def stems(outputs,d):
    y=outputs['out'];body=outputs['body']*d.level.as_dsp_float();direct=(outputs['pitched']+outputs['bite'])*d.level.as_dsp_float()
    np.testing.assert_allclose(y,direct+body,rtol=0,atol=2e-14)
    return y,body,direct

def compensated(y,body,gain):return y if gain==1 else y+(gain-1)*body

def loss(reference,predicted):
    r=float(reference.sum());q=float(predicted.sum())
    if min(r,q)<=FLOOR:raise ValueError('Negligible comparison power')
    return .5*float(np.sum((np.sqrt(reference/r)-np.sqrt(predicted/q))**2))

def scalar(base,power,baseline=False):
    if baseline:return 1.
    if min(base,power)<=FLOOR:return None
    value=float(np.sqrt(base/power));return value if value<=16 else None

def weighted(values,weights):return float(np.dot(weights,values))
def choose(scores):return min((name for name in ARMS[:-1] if scores.get(name) is not None),key=lambda name:scores[name])
def isolated_data(out):
    p=protocol(out);data=matched.control_data(Path(p['parent']));rows=read(Path(p['corpus'])/'samples.json')['rows'];probes={name:Probe(data,BodyFeedOptions.parse(raw)) for name,raw in p['arms'].items()};return p,rows,probes

def isolated_fit(out):
    p,rows,probes=isolated_data(out);folder=out/'isolated';folder.mkdir();frozen={};parent=Path(p['corpus'])
    for fam in p['seeds']:
        frozen[fam]={}
        for src in ('iowa','tinysol'):
            rr=[r for r in rows if r['key'] in p['train'] and r['source']['family']==fam and r['source']['source']==src];w=source.weights([r['source'] for r in rr]);cache={};bodypowers={};metrics={};gains={};rawscores={};compscores={}
            analyzer=probes['1000'].analyzer;targets={r['key']:source.target(parent,r)[0] for r in rr}
            for name,probe in probes.items():
                cache[name]={};powers=[]
                for row in rr:
                    outputs,d,notes=probe.outputs(row,seed(p,row));y,b,direct=stems(outputs,d);cache[name][row['key']]=(y,b);powers.append(float(analyzer.mean_spectrum(b).sum()))
                bodypowers[name]=weighted(powers,w)
            for name in ARMS:
                g=None if name=='muted' else scalar(bodypowers['1000'],bodypowers[name],name=='1000');gains[name]=g;raw=[];comp=[];metrics[name]={}
                for row in rr:
                    y,b=cache[name][row['key']];ref=targets[row['key']];a=loss(ref,analyzer.mean_spectrum(y));v=loss(ref,analyzer.mean_spectrum(compensated(y,b,g))) if g is not None else None
                    raw.append(a)
                    if v is not None:comp.append(v)
                    metrics[name][row['key']]=dict(rawLoss=a,compensatedLoss=v)
                rawscores[name]=weighted(raw,w);compscores[name]=weighted(comp,w) if comp else None
            primary=choose(compscores);secondary=choose(rawscores)
            selected_options=replace(BodyFeedOptions.parse(p['arms'][primary]),body_multiplier=gains[primary])
            frozen[fam][src]=dict(gains=gains,primary=primary,rawWinner=secondary,selectedOptions=selected_options.payload(),selectedFactoryIdentity=get_injector(config(selected_options)()).inject(BowedInstrumentFactory).implementation_id,bodyPowers=bodypowers,rawScores=rawscores,compensatedScores=compscores)
            save(folder/f'{fam}-{src}-training.json',metrics);print('Isolated fit',fam,src,'primary',primary,'raw',secondary,'gains',gains,flush=True)
    save(folder/'frozen.json',frozen);save(folder/'fit-complete.json',dict(files=pins(folder),renders=sum(x.calls for x in probes.values())));protocol(out)

def freeze(folder):
    for n,h in read(folder/'fit-complete.json')['files'].items():
        if digest(folder/n)!=h:raise ValueError('Frozen training changed')
    return read(folder/'frozen.json')

def metric(probe,row,y,body,direct,ref):
    q=probe.analyzer.mean_spectrum(y);b=probe.analyzer.mean_spectrum(body).sum();d=probe.analyzer.mean_spectrum(direct).sum()
    return dict(loss=loss(ref,q),powerRatio=float(q.sum()/ref.sum()),bodyPower=float(b),directPower=float(d),bodyToDirectPower=float(b/d) if d>FLOOR else None,peak=float(abs(y).max()),percentile=percentile(probe,q,ref,row['key']))

def isolated_evaluate(out):
    p,rows,probes=isolated_data(out);folder=out/'isolated'
    if (folder/'complete.json').exists():raise ValueError('Preserve evaluation')
    f=freeze(folder);parent=Path(p['corpus']);results=[];proofs=[];audio={};audition_keys={g[1]['mf'] for g in p['auditions'].values()}
    inv=read(parent/'protocol.json')['inventory']
    for row in rows:
        if row['key'] not in p['evaluation']:continue
        s=row['source'];fitted=f[s['family']][s['source']];m=seed(p,row);ref=source.target(parent,row)[0];arms={};base_direct=None
        for name,probe in probes.items():
            outputs,d,notes=probe.outputs(row,m);y,b,direct=stems(outputs,d)
            if base_direct is not None:np.testing.assert_array_equal(direct,base_direct)
            base_direct=direct;gain=fitted['gains'][name];arms[name]=dict(raw=metric(probe,row,y,b,direct,ref),compensated=metric(probe,row,compensated(y,b,gain),b*gain,direct,ref) if gain is not None else None)
            if row['key'] in audition_keys:
                audio[(row['key'],name,'raw')]=y
                if gain is not None:audio[(row['key'],name,'compensated')]=compensated(y,b,gain)
                if name==fitted['primary']:
                    opts=BodyFeedOptions.parse(p['arms'][name]);opts=replace(opts,body_multiplier=gain);factory=get_injector(config(opts)()).inject(BowedInstrumentFactory);actual=factory.create(d).process(notes,{},24000).outputs['out'];expected=compensated(y,b,gain)
                    np.testing.assert_allclose(actual,expected,rtol=0,atol=2e-14)
                    measured=loss(ref,probe.analyzer.mean_spectrum(actual));assert abs(measured-arms[name]['compensated']['loss'])<1e-12
                    proofs.append(dict(key=row['key'],arm=name,maxError=float(abs(actual-expected).max()),options=opts.payload(),factoryIdentity=factory.implementation_id,model=m.payload()))
        results.append(dict(key=row['key'],family=s['family'],source=s['source'],dynamic=s['dynamic'],clean=source.clean(row),pitchStatus=probes['1000'].controls[row['key']]['observation']['notes'][0]['evidence']['pitch']['status'],arms=arms))
        if len(results)%100==0:print('Isolated evaluation',len(results),flush=True)
    import soundfile as sf
    dest=folder/'auditions';dest.mkdir();listening=[]
    for fam,groups in p['auditions'].items():
        key=groups[1]['mf'];row=next(r for r in rows if r['key']==key);ref,_=source.load(row['source'],inv[key]);fitted=f[fam]['tinysol'];primary=fitted['primary'];waves={'reference':ref,'baseline':audio[(key,'1000','raw')],'selected-raw':audio[(key,primary,'raw')],'selected-compensated':audio[(key,primary,'compensated')],**({'bypass-compensated':audio[(key,'bypass','compensated')]} if (key,'bypass','compensated') in audio else {}),'muted':audio[(key,'muted','raw')]};gain=min(1.,.9/max(abs(y).max() for y in waves.values()))
        sf.write(dest/f'{fam}.wav',np.concatenate([v for y in waves.values() for v in (y*gain,np.zeros(12000))]),24000,subtype='PCM_24');listening.append(dict(family=fam,key=key,order=list(waves),commonGain=float(gain),primary=primary))
    save(folder/'evaluation.json',results);save(folder/'proofs.json',proofs);save(dest/'manifest.json',listening);save(folder/'complete.json',pins(folder));protocol(out)

def phrase_native(ctx,options):
    factory=get_injector(config(options)()).inject(BowedInstrumentFactory);d=definition(ctx['seed']);outputs=factory.create(d).process(ctx['resolved'],{},ctx['frames']).outputs;y,b,direct=stems(outputs,d)
    return y*ctx['gain'],b*ctx['gain'],direct*ctx['gain']

def phrase_power(analyzer,x):
    n=2048;starts=list(range(0,len(x)-n+1,240));return analyzer.powers(x,n,starts).mean(axis=0)

def phrase_weights(prepared):
    strata={v['row']['stratum'] for v in prepared};return [1/len(strata)/sum(t['row']['stratum']==v['row']['stratum'] for t in prepared) for v in prepared]

def phrase_metrics(analyzer,wave,body,direct,prepared):
    records=[]
    for item in prepared:
        r=item['row'];sl=slice(r['start_frame'],r['stop_frame']);ref=phrase_power(analyzer,item['audio']);q=phrase_power(analyzer,wave[sl]);bp=float(phrase_power(analyzer,body[sl]).sum());dp=float(phrase_power(analyzer,direct[sl]).sum())
        records.append(dict(id=r['id'],stratum=r['stratum'],loss=loss(ref,q),bodyPower=bp,directPower=dp,bodyToDirectPower=bp/dp if dp>FLOOR else None,powerRatio=float(q.sum()/ref.sum()),percentile=analyzer.bands.compare_samples(item['audio'],wave[sl],sample_rate=24000)))
    w=phrase_weights(prepared);return dict(loss=weighted([v['loss'] for v in records],w),bodyPower=weighted([v['bodyPower'] for v in records],w),directPower=weighted([v['directPower'] for v in records],w),rows=records)

def phrase_fit(out):
    p=protocol(out);parent=texture.protocol(Path(p['textureParent']),False);folder=out/'phrases';folder.mkdir();inj=get_injector(FeedStudyConfig());objective=inj.inject(TextureObjective);analyzer=inj.inject(ResonanceAnalyzer);frozen={}
    for track in parent['tracks']:
        fam=track['family'];ctx=texture.context(track,inj);prepared=texture.targets(track,'fit',objective);cache={};raw={};comp={};gains={}
        for name,options in zip(ARMS,OPTIONS):
            cache[name]=phrase_native(ctx,options);raw[name]=phrase_metrics(analyzer,*cache[name],prepared)
            if name=='1000':np.testing.assert_array_equal(cache[name][0],ctx['tagged'])
        for name in ARMS:
            g=None if name=='muted' else scalar(raw['1000']['bodyPower'],raw[name]['bodyPower'],name=='1000');gains[name]=g
            y,b,d=cache[name];comp[name]=phrase_metrics(analyzer,compensated(y,b,g),b*g,d,prepared) if g is not None else None
        primary=choose({n:v['loss'] if v else None for n,v in comp.items()});secondary=choose({n:v['loss'] for n,v in raw.items()});selected_options=replace(BodyFeedOptions.parse(p['arms'][primary]),body_multiplier=gains[primary]);frozen[fam]=dict(primary=primary,rawWinner=secondary,gains=gains,selectedOptions=selected_options.payload(),selectedFactoryIdentity=get_injector(config(selected_options)()).inject(BowedInstrumentFactory).implementation_id,model=ctx['seed'].payload())
        save(folder/f'{fam}-training.json',dict(raw=raw,compensated=comp));print('Phrase fit',fam,'primary',primary,'raw',secondary,'gains',gains,flush=True)
    save(folder/'frozen.json',frozen);save(folder/'fit-complete.json',dict(files=pins(folder)));protocol(out)

def phrase_evaluate(out):
    import soundfile as sf
    p=protocol(out);parent=texture.protocol(Path(p['textureParent']),False);folder=out/'phrases'
    if (folder/'complete.json').exists():raise ValueError('Preserve evaluation')
    f=freeze(folder);inj=get_injector(FeedStudyConfig());objective=inj.inject(TextureObjective);analyzer=inj.inject(ResonanceAnalyzer);results=[]
    for track in parent['tracks']:
        fam=track['family'];ctx=texture.context(track,inj);prepared=texture.targets(track,'validation',objective);arms={};cache={};primary=f[fam]['primary'];proofs=[];base_direct=None
        for name,options in zip(ARMS,OPTIONS):
            y,b,d=phrase_native(ctx,options);cache[name]=(y,b,d)
            if base_direct is not None:np.testing.assert_array_equal(d,base_direct)
            base_direct=d;g=f[fam]['gains'][name];arms[name]=dict(raw=phrase_metrics(analyzer,y,b,d,prepared),compensated=phrase_metrics(analyzer,compensated(y,b,g),b*g,d,prepared) if g is not None else None)
            if name in (primary,'bypass') and g is not None:
                opts=replace(options,body_multiplier=g);direct_render,_,_=phrase_native(ctx,opts);expected=compensated(y,b,g);np.testing.assert_allclose(direct_render,expected,rtol=0,atol=2e-14)
                base=config(opts,True)
                class Tiny(base):
                    def get_block_options(self):return BlockOptions(137)
                replay=studio_replay(definition(ctx['seed']),ctx['notes'],ctx['frames'],Tiny,folder)*ctx['gain'];np.testing.assert_array_equal(direct_render,replay)
                proofs.append(dict(arm=name,options=opts.payload(),factoryIdentity=get_injector(config(opts)()).inject(BowedInstrumentFactory).implementation_id,maxCacheError=float(abs(expected-direct_render).max()),nativeBlockExact=True))
        reference,rate=sf.read(track['reference']);assert rate==24000;sl=slice(track['start_frame'],track['stop_frame']);y,b,d=cache[primary];by,bb,bd=cache['bypass']
        waves={'reference':reference,'baseline':cache['1000'][0][sl],'selected-raw':y[sl],'selected-compensated':compensated(y,b,f[fam]['gains'][primary])[sl],**({'bypass-compensated':compensated(by,bb,f[fam]['gains']['bypass'])[sl]} if f[fam]['gains']['bypass'] is not None else {}),'muted':cache['muted'][0][sl]};gain=min(1.,.9/max(abs(v).max() for v in waves.values()));dest=folder/fam;dest.mkdir()
        sf.write(dest/'comparison.wav',np.concatenate([part for v in waves.values() for part in (v*gain,np.zeros(12000))]),24000,subtype='PCM_24')
        for name,wave in waves.items():sf.write(dest/(name+'.wav'),wave*gain,24000,subtype='PCM_24')
        results.append(dict(family=fam,arms=arms,primary=primary,rawWinner=f[fam]['rawWinner'],proofs=proofs,order=list(waves),commonGain=float(gain)));print('Phrase evaluation',fam,{n:100*np.sqrt(v['compensated']['loss']) if v['compensated'] else None for n,v in arms.items()},flush=True)
    save(folder/'evaluation.json',results);save(folder/'complete.json',pins(folder));protocol(out)

def report(out):
    p=protocol(out,False);isolated=read(out/'isolated/evaluation.json');phrases=read(out/'phrases/evaluation.json');corpus={r['key']:r for r in read(Path(p['corpus'])/'samples.json')['rows']};f=freeze(out/'isolated');summary={}
    for fam in p['seeds']:
        summary[fam]=dict(isolated={},phrase={})
        for src in ('iowa','tinysol'):
            rows=[r for r in isolated if r['family']==fam and r['source']==src and r['clean']];weights=source.weights([corpus[r['key']]['source'] for r in rows]);arms={}
            for name in ARMS:
                arms[name]={}
                for mode in ('raw','compensated'):
                    if rows[0]['arms'][name][mode] is None:arms[name][mode]=None;continue
                    mm=[r['arms'][name][mode] for r in rows];arms[name][mode]=dict(score=100*np.sqrt(weighted([v['loss'] for v in mm],weights)),median=100*np.sqrt(float(np.median([v['loss'] for v in mm]))),bodyToDirectPower=weighted([v['bodyPower'] for v in mm],weights)/weighted([v['directPower'] for v in mm],weights),powerRatio=weighted([v['powerRatio'] for v in mm],weights))
            summary[fam]['isolated'][src]=dict(n=len(rows),primary=f[fam][src]['primary'],rawWinner=f[fam][src]['rawWinner'],arms=arms)
        item=next(t for t in phrases if t['family']==fam);summary[fam]['phrase']=dict(primary=item['primary'],rawWinner=item['rawWinner'],arms={n:{mode:dict(score=100*np.sqrt(v[mode]['loss']),bodyToDirectPower=v[mode]['bodyPower']/v[mode]['directPower']) if v[mode] else None for mode in ('raw','compensated')} for n,v in item['arms'].items()})
    save(out/'summary.json',dict(results=summary,limits=p['limits']));save(out/'complete.json',pins(out));print(json.dumps(summary,indent=2))

def audit(out):
    p=protocol(out,False)
    with zipfile.ZipFile(out/'source.zip') as z:
        for n,h in p['code'].items():
            if sha256(z.read(n)).hexdigest()!=h:raise ValueError('Source archive mismatch')
    for n,h in read(out/'complete.json').items():
        if digest(out/n)!=h:raise ValueError('Artifact changed '+n)
    print('Verified body-feed experiment',out)

def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True);reg=sub.add_parser('register');reg.add_argument('parent',type=Path);reg.add_argument('texture_parent',type=Path);reg.add_argument('out',type=Path)
    for name in ('fit','evaluate','report','audit','run'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.texture_parent,a.out)
    elif a.action=='fit':isolated_fit(a.out);phrase_fit(a.out)
    elif a.action=='evaluate':isolated_evaluate(a.out);phrase_evaluate(a.out)
    elif a.action=='report':report(a.out)
    elif a.action=='audit':audit(a.out)
    else:isolated_fit(a.out);phrase_fit(a.out);isolated_evaluate(a.out);phrase_evaluate(a.out);report(a.out);audit(a.out)
