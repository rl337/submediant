"""One registered batch, independent scratch/extended isolated-event comparisons."""
import argparse,json,re,math,io,zipfile,platform
from pathlib import Path
from hashlib import sha256,sha1
from dataclasses import replace
from urllib.parse import quote
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.component_model import require,RATE
from submediant.instrument_description import canonical_json
from submediant.batch_trial_models import BatchTrialModel,BatchTrialRenderer,TARGETS,prior,bass_truncation_capacity
from submediant.physical_modeler import PhysicalModelerConfig
from submediant.percussion_preparation import AcousticPreparation,PreparationOptions
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new,wav_file
from scripts.batch_reference_sources import DATA
from scripts.guitar_reference_sources import fetch_bytes,save_new
ROOT=Path(__file__).resolve().parents[1]
MAIN=Path('/Users/richard/dev/submediant')
STEPS=(.2,.06,.015)

class BatchConfig(PhysicalModelerConfig):
    def get_trial_renderer_class(self):return BatchTrialRenderer
    def configure(self):
        super().configure();self.register_instance(PreparationOptions,PreparationOptions())
        self.register(AcousticPreparation,AcousticPreparation,singleton=True)
        self.register(BatchTrialRenderer,self.get_trial_renderer_class(),singleton=True)

def read(p):return json.loads(p.read_text())
def pin(p):return sha256(p.read_bytes()).hexdigest()
def catalog(name):return read(DATA/name/'catalog.json')

def bass_slots(source):
    cat=catalog(source);index={e['path']:e for e in cat['files']};text=(DATA/source/'metadata'/f'{source}_clean.sfz').read_text();group={};rows=[]
    for section in re.finditer(r'<(group|region)>(.*?)(?=<|\Z)',text,re.S):
        kind,body=section.groups()
        if kind=='group':group=dict(re.findall(r'\b(pitch_keycenter|key)=(\d+)',body));continue
        match=re.search(r'sample=([^\r\n]+)',body)
        if not match:continue
        path=match.group(1).strip().replace('\\','/');layer='mf' if source=='fashionbass' else 'f'
        take=re.search('_'+layer+r'_rr([12])\.wav$',path);key=int(group.get('pitch_keycenter',group.get('key',0)));pitch=key-12 if source=='growlybass' else key
        if take and 28<=pitch<=58:rows.append(dict(path=path,pitch=pitch,source_mapping_key=key,source_octave_offset=-12 if source=='growlybass' else 0,take=int(take[1])))
    pitches=sorted({r['pitch'] for r in rows})[:8];require(len(pitches)==8,'Need eight bass pitch groups')
    result=[]
    for row in rows:
        if row['pitch'] not in pitches:continue
        result.append(dict(row,**{k:index[row['path']][k] for k in ('bytes','git_blob')},source=source,
            role='train' if pitches.index(row['pitch'])%2==0 else 'evaluation',frames=24000,velocity=.56,seed=337 if pitches.index(row['pitch'])%2==0 else 991))
    require(len(result)==16,'Expected two takes for every bass pitch group');return result

def drum_slots(target):
    source='rusty' if target=='floor-tom' else 'drums';cat=catalog(source)
    prefixes={'kick':'Samples/mid/kick/mid_kick_snoff_','snare':'Samples/snaremic/snare/snaremic_snare_center_',
        'high-tom':'Samples/mid/htom/mid_htom_center_','low-tom':'Samples/mid/ltom/mid_ltom_center_',
        'floor-tom':'Samples/tom_18/center/cl/t18_','crash':'Samples/mid/crash/mid_crash_crash_',
        'ride':'Samples/mid/ride/mid_ride_ride_','closed-hat':'Samples/mid/hh/mid_hh_closed_','open-hat':'Samples/mid/hh/mid_hh_open_'}
    entries=[]
    for e in cat['files']:
        if e['path'].startswith(prefixes[target]):
            match=re.search(r'_vl(\d+)(?:_rr(\d+))?\.flac$',e['path'])
            if match and int(match[2] or 1)<=2:entries.append(dict(e,layer=int(match[1]),take=int(match[2] or 1)))
    layers=sorted({e['layer'] for e in entries});require(len(layers)>=3,'Missing drum layers: '+target)
    chosen=(layers[0],layers[len(layers)//2],layers[-1]);require(len(set(chosen))==3,'Degenerate velocity split')
    rows=[]
    for e in entries:
        if e['layer'] not in chosen:continue
        train=e['layer']!=chosen[1]
        rows.append(dict(e,source=source,pitch=None,role='train' if train else 'evaluation',frames=96000 if target in ('crash','ride','open-hat') else 48000,
            velocity=round(.25+.55*(e['layer']-layers[0])/max(1,layers[-1]-layers[0]),3),seed=337 if train else 991))
    return rows

def register(out,previous=None):
    require(not out.exists(),'Preserve existing batch')
    targets=[];pins={}
    if previous is not None:
        require((previous/'batch-report.json').is_file(),'Missing previous batch report')
        pins[str(previous/'batch-report.json')]=pin(previous/'batch-report.json')
    qualification=ROOT/'build/bass-source-qualification-v1.json'
    require(qualification.is_file(),'Growlybass octave mapping needs recorded source qualification')
    pins[str(qualification)]=pin(qualification)
    for name in ('fashionbass','growlybass','drums','rusty'):
        cat=catalog(name);pins[str(DATA/name/'catalog.json')]=pin(DATA/name/'catalog.json')
        licenses=[e for e in cat['metadata'] if Path(e['path']).name.lower().startswith('license')]
        require(licenses,'Missing source license')
        for e in cat['metadata']:
            path=DATA/name/'metadata'/e['path'];require(pin(path)==e['sha256'],'Metadata changed');pins[str(path)]=pin(path)
        require(any('CC0' in (DATA/name/'metadata'/e['path']).read_text() for e in licenses),'Source needs licensing review')
    cello_dir=MAIN/'build/cello-study';cello_report=read(cello_dir/'reference-fit.json')
    for name in ('reference-fit.json','reference.wav','reference.ogg'):pins[str(cello_dir/name)]=pin(cello_dir/name)
    require(pins[str(cello_dir/'reference.ogg')]==cello_report['sha256'],'Cello source changed')
    for target in TARGETS:
        if target.endswith('bass'):slots=bass_slots('growlybass' if target=='cedar-bass' else 'fashionbass')
        elif target=='cello':
            slots=[]
            for role,key in (('train','trainingCandidates'),('evaluation','heldoutCandidates')):
                records=cello_report[key];selected=np.linspace(0,len(records)-1,8,dtype=int)
                for i in selected:
                    row=records[i];slots.append(dict(source='cello',path=str(cello_dir/'reference.wav'),frame=row['frame'],pitch=row['midi'],f0=row['f0'],frames=2048,velocity=.56,role=role,seed=337 if role=='train' else 991))
        else:slots=drum_slots(target)
        for i,s in enumerate(slots):s['id']=f'{target}-{i}'
        predecessor=previous/target/'frozen.json' if previous is not None else None
        if predecessor is not None and predecessor.is_file():pins[str(predecessor)]=pin(predecessor)
        targets.append(dict(id=target,slots=slots,previous_frozen=str(predecessor) if predecessor is not None and predecessor.is_file() else None,priors={path:prior(target,path).payload() for path in ('scratch','extended')},
            exposure='Retrospective development; native percussion/cello profiles may have seen these sources.' if not target.endswith('bass') else 'New pitch-group split; source-specimen proxy, not measured Cedar/solid-wood geometry.'))
    solid=ROOT/'build/solid-guitar-v1/evaluation'
    for name in ('report.json','complete.json','opened.json'):pins[str(solid/name)]=pin(solid/name)
    source=snapshot();out.mkdir(parents=True)
    write_new(out/'protocol.json',dict(format='submediant.multi-family-trials',version=1,supersedes=str(previous) if previous is not None else None,source_correction='Growlybass SFZ uses an octave-up keyboard mapping. First failed training file measured MIDI25.22 against mapping37. New slots fix -12 before decoding and exclude notes below E1; unchanged pitch gate checks all selected files.',targets=targets,input_pins=pins,
        source_catalogs={n:dict(repository=catalog(n)['repository'],commit=catalog(n)['commit'],license='Pinned CC0 LICENSE plus original README qualifications') for n in ('fashionbass','growlybass','drums','rusty')},
        search=dict(parameters={t['id']:{path:list(prior(t['id'],path).bounds) for path in ('scratch','extended')} for t in targets},minimum_coverage='First full sweep visits both directions for every eligible coordinate unless clamped to current value or rejected; fixed proposal cap may end later sweeps.',steps=STEPS,order='declared parameter order; negative then positive; strict training improvement >1e-12; rounded to actual precision',max_trials=36,starts=1,qualification='Bounded single-start pilot, not convergence or equal model capacity'),
        objective='Mean recording loss: mean squared absolute11-band trajectories and normalized temporal shares; pitched voices additionally11 note-relative shares. Equal group means (pitch or velocity layer). No fitted gain; diagnostics separate.',
        processing='Mono mean channels, resample_poly to24k; first1%-of-early-peak onset, fixed observation with zero padding only after file end. Bass independent ACF gate35–800Hz within75cents. Cello exact historically selected85ms stable windows. Cymbal observations4s; otherdrums2s; bass1s.',
        scope='Isolated-event calibration adapters, not installed equipment or performance integration. Bass64modes truncate upper bandwidth. Cello prescribed Helmholtz-motion harmonic proxy, not friction solve; only sustained-window comparison. Plate cloud is statistical, membrane modes idealized. No geometry recovered.',
        unvalidated=['cello attack/release/bow-pressure/slurs/pizzicato','bass handling noise and sympathetic coupling','cymbal bell/edge changes, choke sequences and pedal transitions','independent-instrument transfer','native placement/video'],
        prior_solid_study=dict(path=str(solid),status='Previously completed two-path study; no reserved data reopened'),
        bass_capacity_prior=[bass_truncation_capacity(prior('cedar-bass','scratch'),p) for p in (28,33,38,43,58)],
        velocity_policy='Native percussion may change timbre with rank velocity; scratch velocity is gain only. Scale-invariant fitting cannot establish learned dynamic response for scratch. No strike-force interpolation claim.',
        no_promotion=True,code_sha256={k:sha256(v).hexdigest() for k,v in source.items()}))
    with zipfile.ZipFile(out/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for n,b in source.items():z.writestr(n,b)
    write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json'),source_sha256=pin(out/'source.zip')))
    print(out/'protocol.json',flush=True)

def checked(out):
    p=read(out/'protocol.json');r=read(out/'registered.json')
    require(pin(out/'protocol.json')==r['protocol_sha256'] and pin(out/'source.zip')==r['source_sha256'],'Batch registration changed')
    require({n:sha256(b).hexdigest() for n,b in snapshot().items()}==p['code_sha256'],'Batch source changed')
    require(all(pin(Path(n))==v for n,v in p['input_pins'].items()),'Batch metadata/source changed')
    return p

def load_slot(slot,protocol):
    import soundfile as sf
    if slot['source']=='cello':
        with sf.SoundFile(slot['path']) as audio:
            require(audio.samplerate==RATE and audio.channels==1,'Cello format changed');audio.seek(slot['frame']);x=audio.read(slot['frames'],dtype='float64')
        return x,dict(onset=slot['frame'],f0=slot['f0'])
    require(slot['role'] in ('train','evaluation'),'Reserved slot cannot be decoded')
    src=protocol['source_catalogs'][slot['source']];path=DATA/slot['source']/'audio'/slot['path']
    require(path.resolve().is_relative_to((DATA/slot['source']/'audio').resolve()),'Unsafe reference path')
    if path.exists():
        require(path.stat().st_size<=12000000,'Cached reference byte bound');raw=path.read_bytes()
    else:
        raw=fetch_bytes(f'https://raw.githubusercontent.com/{src["repository"]}/{src["commit"]}/'+quote(slot['path']),12000000)
        require(len(raw)==slot['bytes'] and sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==slot['git_blob'],'Source pin mismatch');save_new(path,raw)
    require(len(raw)==slot['bytes'] and sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==slot['git_blob'],'Cached source changed')
    with sf.SoundFile(io.BytesIO(raw)) as audio:
        require(8000<=audio.samplerate<=96000 and 1<=audio.channels<=2 and 0<audio.frames<=audio.samplerate*30,'Unbounded audio header')
        rate=audio.samplerate;x=audio.read(dtype='float64',always_2d=True).mean(axis=1)
    require(np.isfinite(x).all() and max(abs(x),default=0)<1,'Clipped or nonfinite reference')
    gcd=math.gcd(rate,RATE);x=signal.resample_poly(x,RATE//gcd,rate//gcd)
    peak=max(abs(x[:4800]),default=0);require(peak>1e-6,'No early attack')
    onset=int(np.flatnonzero(abs(x[:4800])>=.01*peak)[0]);x=x[onset:];frames=slot['frames'];out=np.zeros(frames);out[:min(frames,len(x))]=x[:frames]
    f0=None
    if slot['pitch'] is not None:
        segment=out[1200:12000].copy();segment-=segment.mean();corr=signal.correlate(segment,segment,method='fft')[len(segment)-1:]
        lags=np.arange(30,686);energy=np.r_[0,np.cumsum(segment*segment)];norm=corr[lags]/np.sqrt(np.maximum(1e-30,energy[len(segment)-lags]*(energy[-1]-energy[lags])))
        peaks,_=signal.find_peaks(norm);require(len(peaks)>0 and max(norm[peaks])>.5,'Ambiguous bass pitch')
        eligible=peaks[norm[peaks]>=max(.5,.9*max(norm[peaks]))];lag=lags[eligible[0]];f0=float(RATE/lag)
        require(abs(1200*math.log2(f0/(440*2**((slot['pitch']-69)/12))))<=75,'Bass pitch disagrees with metadata')
    return out,dict(onset=onset,f0=f0,source_sha256=sha256(raw).hexdigest(),zero_padding=max(0,frames-len(x)))

def vector(analyzer,x,f0):
    energy=float(x@x);require(energy>1e-14,'Silent trial')
    edges=np.linspace(0,len(x),2 if len(x)<4096 else 6,dtype=int);values=[]
    temporal=np.array([x[a:b]@x[a:b] for a,b in zip(edges[:-1],edges[1:])])/energy
    values.extend(temporal/np.sqrt(5))
    for a,b in zip(edges[:-1],edges[1:]):
        result=analyzer.analyze_samples(x[a:b],sample_rate=RATE);absolute=result.composition_share
        values.extend(np.zeros(11) if absolute is None else absolute/np.sqrt(55))
        if f0 is not None:
            spectrum=result.mean_power_spectrum;hz=np.fft.rfftfreq(analyzer.options.window_frames,1/RATE)
            centers=np.array((.5,.75,1,1.5,2,3,4,6,8,10,12))*f0
            from submediant.spectral_energy import partition
            weights=partition(replace(analyzer.options,centers_hz=tuple(float(c) for c in centers)));power=weights@spectrum;values.extend(power/max(power.sum(),1e-30)/np.sqrt(55))
    return np.asarray(values)

def predicted(renderer,model,slot):
    n=slot['frames'];raw=renderer.render(model,slot['pitch'],n+3600 if model.target=='cello' else n,slot['seed'],slot['velocity'])
    return raw[3600:3600+n] if model.target=='cello' else raw

def fit_one(renderer,analyzer,model,rows,max_trials):
    targets=[vector(analyzer,x,meta['f0']) for s,x,meta in rows];trials=[];calls=0
    def score(m):
        nonlocal calls
        grouped={}
        for (slot,x,meta),target in zip(rows,targets):
            y=predicted(renderer,m,slot);calls+=1;d=vector(analyzer,y,meta['f0'])-target
            group=slot['pitch'] if slot['pitch'] is not None else slot['layer'];grouped.setdefault(group,[]).append(float(d@d))
        return float(np.mean([np.mean(v) for v in grouped.values()]))
    best=score(model);baseline=best;selected=model
    for step in STEPS:
        for name,lo,hi,digits in model.bounds:
            for sign in (-1,1):
                if len(trials)>=max_trials:break
                p=selected.parameters;p[name]=round(min(hi,max(lo,p[name]+sign*step*(hi-lo))),digits)
                if p==selected.parameters:continue
                try:candidate=selected.with_parameters(p);value=score(candidate)
                except ValueError as error:trials.append(dict(parameter=name,value=p[name],rejected=str(error)));continue
                accepted=value<best-1e-12;trials.append(dict(parameter=name,value=p[name],loss=value,accepted=accepted))
                if accepted:selected,best=candidate,value
            if len(trials)>=max_trials:break
        if len(trials)>=max_trials:break
    return selected,dict(baseline_loss=baseline,training_loss=best,trials=trials,render_calls=calls,budget=max_trials,termination='budget-exhausted' if len(trials)>=max_trials else 'schedule-complete; not convergence')

def run_target(out,target_id):
    p=checked(out);target=next(t for t in p['targets'] if t['id']==target_id);folder=out/target_id
    require(not folder.exists(),'Preserve previous target attempt');folder.mkdir()
    write_new(folder/'started.json',dict(protocol_sha256=pin(out/'protocol.json')))
    try:
        injector=get_injector(BatchConfig());renderer=injector.inject(BatchTrialRenderer);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
        train=[]
        for s in target['slots']:
            if s['role']=='train':
                x,meta=load_slot(s,p);train.append((s,x,meta))
        models={};fits={}
        for path in ('scratch','extended'):
            base=BatchTrialModel.parse(canonical_json(target['priors'][path]));models[path+'-prior']=base
            selected,report=fit_one(renderer,analyzer,base,train,p['search']['max_trials']);models[path+'-fit']=selected;fits[path]=report
            print(target_id,path,report['baseline_loss'],'->',report['training_loss'],flush=True)
        if target.get('previous_frozen'):
            require({k:v.payload() for k,v in models.items()}==read(Path(target['previous_frozen']))['models'],'Repair changed frozen models; do not silently refit after exposure')
        write_new(folder/'frozen.json',dict(models={k:v.payload() for k,v in models.items()},fits=fits,bass_capacity={k:[bass_truncation_capacity(m,s['pitch']) for s,_,_ in train] for k,m in models.items() if m.mechanism=='magnetic-pluck'},renderer=renderer.implementation_identity()))
        frozen_pin=pin(folder/'frozen.json');write_new(folder/'evaluation-opened.json',dict(frozen_sha256=frozen_pin))
        rows=[]
        for s in target['slots']:
            x,meta=load_slot(s,p);ref=vector(analyzer,x,meta['f0']);results={}
            for name,model in models.items():
                y=predicted(renderer,model,s);delta=vector(analyzer,y,meta['f0'])-ref
                results[name]=dict(loss=float(delta@delta),rms_error_db=float(10*np.log10((y@y)/(x@x))),peak=float(max(abs(y))),
                    timbre=timbre.compare_steady(x,y,sample_rate=RATE,fundamental_hz=meta['f0']) if target_id=='cello' else timbre.compare(x,y,sample_rate=RATE,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)) if meta['f0'] else (),anchor_source='Measured/registered note anchor; none for unpitched percussion'))
                if s['role']=='evaluation' and s==next(z for z in target['slots'] if z['role']=='evaluation'):
                    wav_file(folder/(name+'.wav'),y,4)
            rows.append(dict(slot=s,processing=meta,comparisons=results))
        summary={}
        for role in ('train','evaluation'):
            summary[role]={}
            selected=[r for r in rows if r['slot']['role']==role]
            for name in models:
                groups={}
                for r in selected:groups.setdefault(r['slot']['pitch'] if r['slot']['pitch'] is not None else r['slot']['layer'],[]).append(r['comparisons'][name]['loss'])
                summary[role][name]=float(np.mean([np.mean(v) for v in groups.values()]))
        checked(out);require(pin(folder/'frozen.json')==frozen_pin,'Frozen model changed')
        for s in target['slots']:load_slot(s,p)
        write_new(folder/'report.json',dict(summary=summary,rows=rows,scope=p['scope'],exposure=target['exposure'],unvalidated=p['unvalidated'],promotion=False))
        write_new(folder/'complete.json',dict(status='complete',files={f.name:pin(f) for f in folder.iterdir()}))
        print(target_id,'evaluation',json.dumps(summary['evaluation']),flush=True)
    except BaseException as error:
        write_new(folder/'failed.json',dict(error=str(error)));raise

def audit_target(folder):
    completion=read(folder/'complete.json');require(completion['status']=='complete','Incomplete target')
    for name,digest in completion['files'].items():
        require(Path(name).name==name and pin(folder/name)==digest,'Target artifact changed')

def run(out):
    p=checked(out);failures=[]
    for target in p['targets']:
        if (out/target['id']/'complete.json').exists():
            audit_target(out/target['id']);continue
        if (out/target['id']).exists():failures.append(target['id']);continue
        try:run_target(out,target['id'])
        except Exception as error:failures.append(target['id']);print('FAILED',target['id'],str(error),flush=True)
    report=dict(targets={t['id']:read(out/t['id']/'report.json')['summary'] if (out/t['id']/'complete.json').exists() else dict(status='failed',evidence=str(out/t['id'])) for t in p['targets']},failures=failures,solid=p['prior_solid_study'],scope=p['scope'],no_promotion=True)
    write_new(out/'batch-report.json',report)
    if not failures:
        for target in p['targets']:audit_target(out/target['id'])
        write_new(out/'complete.json',dict(status='complete',report_sha256=pin(out/'batch-report.json'),targets={t['id']:pin(out/t['id']/'complete.json') for t in p['targets']}))
    print(out/'batch-report.json',flush=True)

def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('register','run','target'));parser.add_argument('output',type=Path);parser.add_argument('--target',choices=TARGETS);parser.add_argument('--previous',type=Path)
    args=parser.parse_args(argv)
    if args.action=='register':register(args.output,args.previous)
    elif args.action=='run':run(args.output)
    else:require(args.target is not None,'Specify target');run_target(args.output,args.target)
