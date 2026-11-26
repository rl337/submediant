"""Registered broad-register bowed study; corpus access stays outside runtime DSP."""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
import json
import math
from pathlib import Path, PurePosixPath
import tarfile
import time
import zipfile

import numpy as np
from scipy import signal
from pyiv import get_injector
from scripts.bowed_physics_study import (ROOT, StudyConfig, read, pin, fetch, rounded_model)
from scripts.bowed_reference_sources import role_for
from scripts.auto_modeler import write_new
from scripts.physical_modeler import snapshot
from scripts.check_string_trio import build_session
from submediant.bowed_physics import TUNINGS, BowedPhysicsModel, scratch_model, definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions, Excitation
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require

RATE=24000
VELOCITIES={'pp':.35,'mf':.6,'ff':.8}
RATIOS=np.array((.5,.75,1,1.5,2,3,4,6,8,10,12))


def physical_string(row):
    tuning=TUNINGS[row['family']]
    if row['source']=='tinysol':
        n=float(row['string']);require(n.is_integer() and 1<=n<=4,'Invalid TinySOL string')
        index=4-int(n)
    else:
        letters=('G','D','A','E') if row['family']=='violin' else ('C','G','D','A')
        require(row['string'] in letters,'Invalid Iowa string');index=letters.index(row['string'])
    require(tuning[index]<=row['pitch']<=tuning[index]+24,'Outside supported physical string register')
    return 'string-'+str(index+1)


def probe_note(row):
    return BowedNote('probe',0,RATE,row['pitch'],VELOCITIES[row['dynamic']],'melody',
        bow=BowTechnique(string=physical_string(row),excitation=Excitation('arco' if row['articulation']=='arco' else 'pizzicato')))


def render(factory,model,row):
    d=definition(model)
    options=BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat(),performance_mode=PerformanceMode.NON_EXPRESSIVE)
    notes=BowedPerformer(options).resolve(d,(probe_note(row),),(),BeatClock(120))
    return factory.create(d).process(notes,{},RATE).outputs['out']


def estimate_f0(x):
    """Label-independent normalized-difference estimate, with spectral support."""
    x=np.asarray(x,dtype=float);x=x-x.mean();n=len(x)
    require(n>=4800 and np.isfinite(x).all() and x@x>1e-10,'Silent/invalid pitch window')
    maxlag=math.ceil(RATE/50);minlag=math.floor(RATE/3500)
    corr=signal.fftconvolve(x,x[::-1],mode='full')[n-1:n+maxlag]
    sums=np.r_[0.,np.cumsum(x*x)];lags=np.arange(maxlag+1)
    diff=np.maximum(0,sums[n-lags]+sums[n]-sums[lags]-2*corr)
    cmnd=np.ones(maxlag+1);cmnd[1:]=diff[1:]*lags[1:]/np.maximum(np.cumsum(diff[1:]),1e-30)
    minima=signal.find_peaks(-cmnd)[0]
    eligible=[i for i in minima if minlag<=i<maxlag and cmnd[i]<.18]
    require(bool(eligible),'No stable periodicity')
    lag=eligible[0];a,b,c=cmnd[lag-1:lag+2];delta=.5*(a-c)/(a-2*b+c)
    f0=RATE/(lag+delta);require(50<=f0<=3500,'Pitch outside estimator support')
    nfft=32768;power=abs(np.fft.rfft(x*np.hanning(n),n=nfft))**2;hz=np.fft.rfftfreq(nfft,1/RATE)
    peaks=signal.find_peaks(power,height=power.max()*.02,distance=8)[0]
    peaks=peaks[(hz[peaks]>=40)&(hz[peaks]<=10000)]
    harmonic=np.rint(hz[peaks]/f0)
    supported=(harmonic>=1)&(abs(hz[peaks]-harmonic*f0)<=np.maximum(9.,hz[peaks]*.018))
    require(len(peaks)>0 and power[peaks[supported]].sum()/max(power[peaks].sum(),1e-30)>=.65,'Ambiguous harmonic spacing')
    return float(f0)


def qualify(x,pitch):
    estimates=[estimate_f0(x[a:a+4800]) for a in (4800,9600,14400)]
    f0=float(np.median(estimates))
    require(max(abs(1200*np.log2(np.array(estimates)/f0)))<=35,'Unstable pitch across steady windows')
    require(abs(1200*math.log2(f0/(440*2**((pitch-69)/12))))<=50,'Pitch label mismatch (including octave ambiguity)')
    return f0,estimates


def relative_partition(hz,centers):
    # Same log-triangular partition as shared analysis, evaluated only on real FFT bins.
    w=np.zeros((len(centers),len(hz)));w[0,hz<=centers[0]]=1;w[-1,hz>=centers[-1]]=1
    for i,(a,b) in enumerate(zip(centers[:-1],centers[1:])):
        mask=(hz>=a)&(hz<=b);u=np.log(hz[mask]/a)/np.log(b/a)
        w[i,mask]=1-u;w[i+1,mask]=u
    require(np.allclose(w.sum(axis=0),1,atol=2e-15,rtol=0),'Invalid relative partition')
    return w


def features(analyzer,x,f0):
    energy=float(x@x);require(energy>1e-14,'Silent trial');edges=np.linspace(0,len(x),6,dtype=int)
    values=list(np.array([x[a:b]@x[a:b] for a,b in zip(edges[:-1],edges[1:])])/energy/np.sqrt(5))
    hz=np.fft.rfftfreq(analyzer.options.window_frames,1/RATE);w=relative_partition(hz,RATIOS*f0)
    for a,b in zip(edges[:-1],edges[1:]):
        r=analyzer.analyze_samples(x[a:b],sample_rate=RATE)
        values.extend(np.zeros(11) if r.composition_share is None else r.composition_share/np.sqrt(55))
        power=w@r.mean_power_spectrum;active=int(np.count_nonzero(np.any(w>0,axis=1)))
        values.extend(power/max(power.sum(),1e-30)/np.sqrt(5*active))
    return np.asarray(values)


def weights(rows):
    """Equal source, then dynamic, string, pitch, then repeated recording."""
    paths=[(r['source'],r['dynamic'],physical_string(r),r['pitch']) for r in rows]
    result=[]
    for path in paths:
        value=1.
        for depth in range(4):
            choices={p[depth] for p in paths if p[:depth]==path[:depth]};value/=len(choices)
        value/=paths.count(path);result.append(value)
    require(abs(sum(result)-1)<1e-10,'Invalid objective weights')
    return result


def choose_training(rows):
    groups=defaultdict(list)
    for row in rows:
        if row['role']=='train' and row['articulation']=='arco' and not row.get('excluded'):
            groups[(row['family'],row['source'],row['dynamic'],physical_string(row))].append(row)
    selected=set()
    for group in groups.values():
        pitches=sorted(set(r['pitch'] for r in group))
        chosen={pitches[i] for i in (0,len(pitches)//2,len(pitches)-1)}
        selected.update(r['key'] for r in group if r['pitch'] in chosen)
    return selected


def validate_member(member):
    path=PurePosixPath(member.name)
    require(not path.is_absolute() and '..' not in path.parts and '\\' not in member.name,'Unsafe archive path')
    require(member.isdir() or member.isfile(),'Archive links/special entries rejected')
    require(member.size<=8000000,'Archive member byte bound')
    return str(path)


def extract(archive,rows,cache):
    wanted={r['id']:r for r in rows};found={};seen=set();total=0
    with tarfile.open(archive,'r:gz') as stream:
        for member in stream:
            name=validate_member(member)
            require(name not in seen,'Duplicate archive path');seen.add(name)
            if name not in wanted:continue
            require(member.isfile(),'Expected regular audio file');total+=member.size
            require(total<=4000000000,'Extraction byte bound')
            path=cache/'tinysol'/name;path.parent.mkdir(parents=True,exist_ok=True)
            with stream.extractfile(member) as source:raw=source.read(8000001)
            require(len(raw)==member.size,'Truncated archive member')
            if path.exists():require(path.read_bytes()==raw,'Existing extracted reference changed')
            else:path.write_bytes(raw)
            found[wanted[name]['key']]=dict(path=str(path.resolve()),sha256=sha256(raw).hexdigest())
    require(set(found)=={r['key'] for r in rows},'Missing requested archive members')
    return found


def register(corpus,out):
    require(not out.exists(),'Preserve study registrations')
    c=read(corpus/'protocol.json');require(pin(corpus/'protocol.json')==read(corpus/'registered.json')['protocol_sha256'],'Corpus protocol changed')
    rows=[]
    for original in c['rows']:
        row=dict(original);row['key']=row['source']+':'+row['id']
        if row['source']=='tinysol':row['role']=role_for(row)
        try:row['physical_string']=physical_string(row)
        except ValueError as e:row['excluded']=str(e)
        if row.get('resampled'):row['excluded']='Resampled derivative excluded'
        require(row['dynamic'] in VELOCITIES,'Unknown dynamic')
        rows.append(row)
    selected=choose_training(rows)
    for row in rows:row['optimizer']=row['key'] in selected
    base,_=build_session();priors={}
    for family in TUNINGS:
        d=next(d for d in base.studio.devices if d.id==family)
        priors[family]={'scratch':scratch_model(family).payload(),'extended':BowedPhysicsModel(family,'extended',d.profile,body_gain=d.body_gain.as_dsp_float(),color=d.color.as_dsp_float(),bite=d.bite.as_dsp_float()).payload()}
    files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,raw in files.items():z.writestr(name,raw)
    p=dict(format='submediant.expanded-bowed-study',version=1,corpus=str(corpus),corpus_sha256=pin(corpus/'protocol.json'),acquisition_sha256=pin(corpus/'acquired.json'),rows=rows,priors=priors,
        code_sha256={name:sha256(raw).hexdigest() for name,raw in files.items()},source_zip_sha256=pin(out/'source.zip'),
        selection='Whole family/pitch groups across sources. Train pitch%3=0 except known development62/67/69. No development or pizzicato optimization. Per source/dynamic/physical-string train arco choose lowest,middle,highest MIDI pitch; all repeats at those pitches.',
        weighting='Equal source, then dynamic within source, physical string, pitch, repeated recording. Recomputed only after reference qualification; require every selected stratum and at least2 pitches per physical string.',
        preprocessing='Header bounded8MB,30s,8–96k,1–2channels. Mono mean and rational resample24k. First5% peak in first2s onset;1s observation no normalization. Three .2s pitch windows at .2,.4,.6s. Label-independent normalized difference50–3500Hz threshold.18, harmonic support.65, stability35cents, label50cents. Reject failures; no octave correction.',
        objective='Five equal temporal windows,11absolute and11F0-relative log partitions; finite bandwidth retains partial support of high relative bands. Unsupported relative coordinates stay zero with full-block-equivalent normalization sqrt(5*observable_band_count) instead of sqrt55; absolute/temporal normalization unchanged. Mean squared115feature error. Reference and candidate share measuredF0 anchor. No gain fitting.',
        search='Original independent priors. Complete coordinate sweeps at steps.20,.06,.015; scratch36,extended18 proposals. Exact model/condition caching. Strict improvement; all6 freeze before evaluation extraction.',
        dynamics=dict(velocities=VELOCITIES,meaning='Authored proxies, not measured force; no new dynamic spectral law.'),
        limits=['Dimensions/materials/forces unknown; inferred coefficients nonunique.','Mixed-source pitch generalization, not unseen-source transfer. Historical exposure unknown, not certified fresh holdouts.','No new velocity-dependent spectral law; normalized objective may be insensitive to dynamics.','Supported physical string span24semitones; outside-range recordings excluded.','Retuned samples retained and flagged; resampled derivatives excluded.','One-second isolated notes do not validate slurs/slides/expression; no automatic native promotion.'])
    write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    print(dict(Counter((r['family'],r['source']) for r in rows if r['optimizer'])),flush=True)


def protocol(out):
    p=read(out/'protocol.json');require(pin(out/'protocol.json')==read(out/'registered.json')['protocol_sha256'],'Study protocol changed')
    require(pin(Path(p['corpus'])/'protocol.json')==p['corpus_sha256'],'Corpus changed')
    require(pin(Path(p['corpus'])/'acquired.json')==p['acquisition_sha256'],'Acquisition inventory changed')
    for filename,digest in p.get('input_sha256',{}).items():require(pin(Path(filename))==digest,'Study input changed: '+filename)
    for name,digest in p['code_sha256'].items():require(pin(ROOT/name)==digest,'Study code changed since registration: '+name)
    return p


def acquire_rows(out,p,rows,phase):
    require(phase in ('training','evaluation'),'Invalid phase')
    if phase=='training':require(all(r['role']=='train' for r in rows),'Evaluation access during training')
    else:
        f=read(out/'frozen.json');require(f['protocol_sha256']==pin(out/'protocol.json'),'Freeze mismatch')
        write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
    require(all(r['role'] not in ('reserved','excluded-resampled') and not r.get('excluded') for r in rows),'Forbidden reference access')
    write_new(out/(phase+'-extraction.json'),dict(keys=[r['key'] for r in rows]))
    corpus=Path(p['corpus']);a=read(corpus/'acquired.json');cache=Path(a['archive']['path']).parent
    archive=Path(a['archive']['path']);require(pin(archive)==a['archive']['sha256'],'Archive changed')
    inventory=extract(archive,[r for r in rows if r['source']=='tinysol'],cache)
    known={r['id']:r for r in a['files']}
    for row in rows:
        if row['source']!='iowa':continue
        path=cache/'iowa'/row['id']
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(fetch(row['url']))
        digest=pin(path)
        if row['id'] in known:require(digest==known[row['id']]['sha256'],'Iowa reference changed')
        inventory[row['key']]=dict(path=str(path.resolve()),sha256=digest)
    write_new(out/(phase+'-inventory.json'),inventory)
    return inventory


def load(row,item):
    import soundfile as sf
    path=Path(item['path']);require(path.stat().st_size<=8000000 and pin(path)==item['sha256'],'Reference changed/oversized')
    with sf.SoundFile(path) as f:
        require(8000<=f.samplerate<=96000 and 1<=f.channels<=2 and 0<f.frames<=30*f.samplerate,'Invalid audio header')
        rate=f.samplerate;x=f.read(dtype='float64',always_2d=True).mean(axis=1)
    gcd=math.gcd(RATE,rate);x=signal.resample_poly(x,RATE//gcd,rate//gcd)
    require(np.isfinite(x).all() and np.max(abs(x))>1e-8,'Silent/invalid reference')
    early=abs(x[:2*RATE]);onset=int(np.flatnonzero(early>=.05*early.max())[0]);x=x[onset:onset+RATE]
    require(len(x)==RATE,'Insufficient onset-aligned observation')
    f0,estimates=qualify(x,row['pitch'])
    return x,dict(f0=f0,pitch_windows=estimates,onset_frame=onset,sha256=item['sha256'],relative_centers_hz=(RATIOS*f0).tolist(),relative_center_below_nyquist=(RATIOS*f0<RATE/2).tolist())


def qualified(rows,inventory,analyzer):
    good=[];rejected=[]
    for row in rows:
        try:
            x,meta=load(row,inventory[row['key']])
            w=relative_partition(np.fft.rfftfreq(analyzer.options.window_frames,1/RATE),RATIOS*meta['f0'])
            meta['relative_supported_bins']=np.count_nonzero(w>0,axis=1).tolist()
            meta['relative_upper_flank_truncated']=[bool(i<10 and RATIOS[i+1]*meta['f0']>RATE/2 and np.any(w[i]>0)) for i in range(11)]
            good.append((row,x,meta,features(analyzer,x,meta['f0'])))
        except ValueError as e:rejected.append(dict(key=row['key'],family=row['family'],source=row['source'],dynamic=row['dynamic'],string=row['physical_string'],reason=str(e)))
    return good,rejected


def fit(out):
    p=protocol(out);require(not (out/'started.json').exists(),'Preserve started studies');write_new(out/'started.json',dict(phase='training'))
    injector=get_injector(StudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    rows=[r for r in p['rows'] if r['optimizer']];inventory=acquire_rows(out,p,rows,'training')
    good,bad=qualified(rows,inventory,analyzer)
    write_new(out/'training-qualification.json',dict(qualified=[dict(key=r['key'],**meta) for r,x,meta,y in good],rejected=bad))
    expected={(r['family'],r['source'],r['dynamic'],r['physical_string']) for r in rows}
    actual={(r['family'],r['source'],r['dynamic'],r['physical_string']) for r,x,m,y in good}
    require(expected==actual,'Qualification removed an entire training stratum')
    for family in TUNINGS:
        for string in ('string-1','string-2','string-3','string-4'):
            require(len({r['pitch'] for r,x,m,y in good if r['family']==family and r['physical_string']==string})>=2,'Sparse qualified string coverage')
    models={};fits={}
    for family in TUNINGS:
        refs=[v for v in good if v[0]['family']==family];w=weights([v[0] for v in refs]);models[family]={};fits[family]={}
        for path in ('scratch','extended'):
            start=BowedPhysicsModel.parse(canonical_json(p['priors'][family][path]));calls=0;cache={};began=time.monotonic()
            def loss(model):
                nonlocal calls
                if model.identity in cache:return cache[model.identity]
                errors=[]
                for row,x,meta,target in refs:
                    y=render(factory,model,row);calls+=1
                    errors.append(float(np.mean((features(analyzer,y,meta['f0'])-target)**2)))
                value=float(np.dot(w,errors));cache[model.identity]=value;return value
            best=start;score=initial=loss(start);trace=[]
            for step in (.20,.06,.015):
                for name,lo,hi in start.bounds:
                    for sign in (-1,1):
                        candidate=rounded_model(best,**{name:min(hi,max(lo,getattr(best,name)+sign*step*(hi-lo)))})
                        value=loss(candidate);accepted=value<score
                        trace.append(dict(parameter=name,value=getattr(candidate,name),step=step,loss=value,accepted=accepted))
                        if accepted:best,score=candidate,value
                print(family,path,'step',step,'loss',score,'renders',calls,flush=True)
            models[family][path+'-prior']=start.payload();models[family][path+'-fit']=best.payload()
            fits[family][path]=dict(initial_loss=initial,training_loss=score,render_calls=calls,elapsed_seconds=time.monotonic()-began,trace=trace,
                weights={r['key']:v for (r,x,m,y),v in zip(refs,w)})
            write_new(out/(family+'-'+path+'-training.json'),dict(models=models[family],fit=fits[family][path]))
    protocol(out)
    write_new(out/'frozen.json',dict(models=models,fit=fits,protocol_sha256=pin(out/'protocol.json'),training_inventory_sha256=pin(out/'training-inventory.json'),training_qualification_sha256=pin(out/'training-qualification.json')))
    print('All six candidates frozen',flush=True)


def evaluate(out):
    p=protocol(out);frozen=read(out/'frozen.json');require(frozen['protocol_sha256']==pin(out/'protocol.json'),'Frozen protocol changed')
    rows=[r for r in p['rows'] if r['role'] in ('train','development','evaluation') and not r.get('excluded')]
    inventory=acquire_rows(out,p,rows,'evaluation')
    injector=get_injector(StudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
    good,bad=qualified(rows,inventory,analyzer);write_new(out/'evaluation-qualification.json',dict(qualified=len(good),rejected=bad))
    reports=[];diagnostics=out/'diagnostics';diagnostics.mkdir()
    for i,(row,x,meta,target) in enumerate(good):
        comparisons={}
        for arm,payload in frozen['models'][row['family']].items():
            model=BowedPhysicsModel.parse(canonical_json(payload));y=render(factory,model,row)
            comparisons[arm]=dict(loss=float(np.mean((features(analyzer,y,meta['f0'])-target)**2)),timbre=timbre.compare(x,y,sample_rate=RATE,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Independent multiwindow pitch qualification'))
        detail=diagnostics/(sha256(row['key'].encode()).hexdigest()+'.json')
        write_new(detail,dict(source=row,preprocessing=meta,comparisons=comparisons))
        reports.append(dict(source=row,preprocessing=meta,comparisons={arm:dict(loss=value['loss']) for arm,value in comparisons.items()},diagnostics=dict(path=str(detail.relative_to(out)),sha256=pin(detail))))
        if (i+1)%25==0:print('Scored',i+1,'of',len(good),flush=True)
    summaries=[]
    for family in TUNINGS:
        for role in ('train','development','evaluation'):
            for source in ('iowa','tinysol'):
                for articulation in ('arco','pizz'):
                    for dynamic in VELOCITIES:
                        subset=[r for r in reports if all(r['source'][k]==v for k,v in dict(family=family,role=role,source=source,articulation=articulation,dynamic=dynamic).items())]
                        if not subset:continue
                        w=weights([r['source'] for r in subset]);summaries.append(dict(family=family,role=role,source=source,articulation=articulation,dynamic=dynamic,count=len(subset),losses={arm:float(np.dot(w,[r['comparisons'][arm]['loss'] for r in subset])) for arm in frozen['models'][family]}))
    write_new(out/'analysis.json',dict(rows=reports,rejected=bad,summary=summaries,limits=p['limits']))
    protocol(out);write_new(out/'complete.json',dict(frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))
    print(out/'analysis.json',flush=True)


def benchmark():
    injector=get_injector(StudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    result=[]
    for family in TUNINGS:
        row=dict(source='iowa',family=family,string='G',pitch=55 if family!='cello' else 43,dynamic='ff',articulation='arco')
        m=scratch_model(family);t=time.monotonic();x=render(factory,m,row);a=features(analyzer,x,440*2**((row['pitch']-69)/12))
        y=render(factory,m,dict(row,dynamic='pp'));b=features(analyzer,y,440*2**((row['pitch']-69)/12))
        result.append(dict(family=family,seconds_per_render_analysis=(time.monotonic()-t)/2,dynamic_feature_mse=float(np.mean((a-b)**2))))
    print(json.dumps(result,indent=2))


def summarize(out):
    complete=read(out/'complete.json')
    require(pin(out/'analysis.json')==complete['analysis_sha256'] and pin(out/'frozen.json')==complete['frozen_sha256'],'Completed report changed')
    frozen=read(out/'frozen.json');analysis=read(out/'analysis.json')
    print('Qualification:',len(analysis['rows']),'qualified;',len(analysis['rejected']),'unavailable')
    for family in TUNINGS:
        for path in ('scratch','extended'):
            fit=frozen['fit'][family][path]
            print(family,path,'training improvement %',round(100*(1-fit['training_loss']/fit['initial_loss']),2),'renders',fit['render_calls'])
            for source in ('iowa','tinysol'):
                rows=[r for r in analysis['rows'] if r['source']['family']==family and r['source']['role']=='evaluation' and r['source']['source']==source and r['source']['articulation']=='arco']
                if not rows:continue
                w=weights([r['source'] for r in rows]);before=float(np.dot(w,[r['comparisons'][path+'-prior']['loss'] for r in rows]));after=float(np.dot(w,[r['comparisons'][path+'-fit']['loss'] for r in rows]))
                print(' ',source,len(rows),'evaluation improvement %',round(100*(1-after/before),2))


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    r=sub.add_parser('register');r.add_argument('corpus',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','summary'):sub.add_parser(name).add_argument('output',type=Path)
    sub.add_parser('benchmark');args=parser.parse_args(argv)
    if args.action=='register':register(args.corpus.resolve(),args.output.resolve())
    elif args.action=='benchmark':benchmark()
    elif args.action=='summary':summarize(args.output.resolve())
    else:(fit if args.action=='fit' else evaluate)(args.output.resolve())
