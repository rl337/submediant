"""Registered violin reduced-response experiment; performance controls stay frozen."""
import argparse
import json
import zipfile
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import signal, optimize
from pyiv import get_injector
from scripts import bowed_texture_study as texture
from scripts import bowed_source_response_study as source
from scripts.luthier_body_feed_study import stems, pins, loss as body_feed_loss
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save, digest, studio_replay
from submediant.bowed_dsp import BowedBodyFactory, BowedInstrumentFactory
from submediant.bowed_physics import definition
from submediant.bowed_contact import parse_contact_candidate
from submediant.luthier_body_response import BodyResponseOptions, ResponseMode, ReducedBowedBody, BodyResponseFactory, BodyResponseRuntimeConfig
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.reference_energy_bands import ReferenceBandAnalyzer

ROOT=Path(__file__).resolve().parents[1]
RATE=24000
NFFT=2048
HOP=240
PENALTY=.0005
MULTIPLIERS=(1.,0.,.5,2.,4.,8.)
GAINS=(-.5,-.25,-.125,.125,.25,.5)
DICTIONARY=tuple(ResponseMode(float(f),t,.5) for f in np.geomspace(250,2400,12) for t in (.04,.12))


def loss(reference,predicted):
    for p in (reference,predicted):
        if not np.isfinite(p).all() or np.any(p<0):raise ValueError('Invalid comparison power spectrum')
    return body_feed_loss(reference,predicted)


class ResponseStudyConfig(source.SourceStudyConfig):
    def get_body_response_options(self):return BodyResponseOptions()
    def configure(self):
        super().configure()
        self.register_instance(BodyResponseOptions,self.get_body_response_options())
        self.register(BowedBodyFactory,BodyResponseFactory,singleton=True)


def config(options,runtime=False):
    base=BodyResponseRuntimeConfig if runtime else ResponseStudyConfig
    class Selected(base):
        def get_body_response_options(self):return options
    return Selected


def transform(x):
    starts=np.arange(0,len(x)-NFFT+1,HOP)
    if not len(starts):raise ValueError('Note shorter than analysis window')
    return np.fft.rfft(np.array([x[s:s+NFFT] for s in starts])*np.hanning(NFFT),axis=1)


def power(z):
    p=abs(z)**2
    p[:,1:-1]*=2
    return p.mean(axis=0)


def options(multiplier,terms):
    return BodyResponseOptions(multiplier,tuple(replace(DICTIONARY[i],gain=g) for i,g in terms))


def combined(base,body,basis,multiplier,terms):
    y=base.copy() if multiplier==1 else base+(multiplier-1)*body
    for i,g in terms:y=y+(g/.5)*basis[i]
    return y


def response_peak(d,opts,refine=True):
    body=ReducedBowedBody(d,opts)
    modes=[*d.profile.modes,*opts.modes]
    frequencies=np.unique(np.clip(np.concatenate([np.linspace(0,12000,4097),*[m.frequency+np.arange(-8,9)*np.log(1000)/(2*np.pi*m.t60) for m in modes]]),0,12000))
    values=abs(body.transfer(frequencies));peak=float(values.max())
    if refine:
        for i in np.where((values[1:-1]>values[:-2])&(values[1:-1]>values[2:]))[0]+1:
            result=optimize.minimize_scalar(lambda f:-float(abs(body.transfer(np.array([f]))[0])),bounds=(frequencies[i-1],frequencies[i+1]),method='bounded')
            peak=max(peak,-float(result.fun))
    return peak


def register(parent,out):
    if out.exists():raise ValueError('Use a new artifact directory')
    parent=parent.resolve();texture.audit(parent)
    original=texture.protocol(parent,False)
    track=next(t for t in original['tracks'] if t['family']=='violin')
    ids={role:sorted({r['note_id'] for r in track['windows'] if r['role']==role}) for role in ('fit','validation')}
    if set(ids['fit'])&set(ids['validation']):raise ValueError('Notes cross split')
    notes={n['index']:n for n in track['notes']}
    if any(notes[i]['duration_frames']<NFFT for group in ids.values() for i in group):raise ValueError('Insufficient note support')
    out.mkdir(parents=True)
    files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    inputs={str(parent/n):digest(parent/n) for n in ('protocol.json','complete.json')}
    for n in (track['reference'],track['f0']):inputs[n]=digest(Path(n))
    # Original parent pins also bind the raw historical replay and frozen controls.
    inputs.update(original['inputs'])
    p=dict(version=1,parent=str(parent),track=track,roles=ids,inputs=inputs,archiveHash=digest(out/'source.zip'),code={n:sha256(b).hexdigest() for n,b in files.items()},
        objective='body-response-v1: equal-note mean full DC-Nyquist squared Hellinger of mean 2048 symmetric-Hann/240-hop power, no demeaning/padding; +0.0005 per added mode on raw squared-loss scale.',
        selection='Baseline retained. Fit gain-only. From every feasible multiplier greedily add up to 3 distinct dictionary modes; strict penalized improvement, fewer modes on ties. Freeze before evaluation; no evaluation selection.',
        dictionary=[dict(frequency=m.frequency,t60=m.t60) for m in DICTIONARY],gains=GAINS,multipliers=MULTIPLIERS,penalty=PENALTY,
        controls='Inherited reference timing, bends, amplitude and contact curves identical before body. Body receives pitched stem only; contact has its unchanged direct path. Entire phrase rendered continuously, then full annotated notes analyzed. No mode resets at note boundaries.',
        guards='Complete complex pitched-source-to-output response peak <=4, grid plus each mode and bandwidth neighbors, local peak refinement; separate contact path unity. Unchanged baseline retained even if over cap. finite output, exact deterministic chunking, native/cache agreement2e-14.',
        harmonicDiagnostic='H1-12 amplitude bands at reference F0, halfwidth max(2FFTbins,.025F0), require separation and <Nyquist; within-note positive-F0 interpolation with bracketing gaps <=30ms only. Frame harmonic amplitudes normalized by sum, time-centered trajectory RMSE; >=8 frames and >=.20s center span; weak reference frames below1e-4 max harmonic power excluded. Report coverage; not bow-force recovery.',
        budget=dict(objectiveCalls=3000,nativeRenders=30),stop='Stop at grid end or first non-improving addition per multiplier. Fail on changed pins, cap, parity or nonfinite output; do not expand grid.',
        license=original['license'],limits=['Previously examined single URMP violin recording; conditional evaluation, not fresh validation.','Same performance and continuous filter state across disjoint fit/evaluation notes.','Effective signed acoustic correction; stable filters do not establish mechanical passivity or string-loading feedback.','Fixed coarse dictionary and bounded greedy search; negative results do not disprove body resonance.','Geometry, microphone, room, bow and instrument identity uncertain; no recovered physical dimensions.','Shared reference amplitude already contains body/room effects; harmonic movement is diagnostic only.','T60 values are hypotheses; cropped notes cannot identify free body decay.','No accepted instrument mutation or promotion.'])
    save(out/'protocol.json',p);save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered violin notes',ids,flush=True)


def protocol(out,live=True):
    p=source.read(out/'protocol.json')
    if digest(out/'protocol.json')!=source.read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    for n,h in p['inputs'].items():
        if digest(Path(n))!=h:raise ValueError('Input changed '+n)
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    if live:
        for n,h in p['code'].items():
            if digest(ROOT/n)!=h:raise ValueError('Code changed '+n)
    return p


def context(p):
    import soundfile as sf
    inj=get_injector(ResponseStudyConfig());ctx=texture.context(p['track'],inj)
    d=definition(ctx['seed']);factory=inj.inject(BowedInstrumentFactory)
    outputs=factory.create(d).process(ctx['resolved'],{},ctx['frames']).outputs
    y,b,direct=stems(outputs,d)
    np.testing.assert_array_equal(y*ctx['gain'],ctx['tagged'])
    ref,rate=sf.read(p['track']['reference']);assert rate==RATE
    full=np.zeros(ctx['frames']);full[p['track']['start_frame']:p['track']['stop_frame']]=ref
    # The native graph feeds only the pitched stem into the body, not contact noise.
    drive=outputs['pitched']*d.level.as_dsp_float()
    basis=np.array([signal.lfilter(*m.coefficients(),drive) for m in DICTIONARY])
    ctx.update(base=y,body=b,direct=direct,basis=basis,reference=full,definition=d,injector=inj)
    return ctx


def note_rows(p,ctx,role):
    rows=[]
    for n in p['track']['notes']:
        if n['index'] not in p['roles'][role]:continue
        a=n['start_frame'];b=a+n['duration_frames'];sl=slice(a,b)
        if a<p['track']['start_frame'] or b>p['track']['stop_frame']:raise ValueError('Note outside reference')
        rows.append(dict(note=n,sl=sl,reference=ctx['reference'][sl],target=power(transform(ctx['reference'][sl])),
            base=transform(ctx['base'][sl]),body=transform(ctx['body'][sl]),basis=np.array([transform(x[sl]) for x in ctx['basis']])))
    return rows


def cached_loss(rows,multiplier,terms):
    return float(np.mean([loss(r['target'],power(combined(r['base'],r['body'],r['basis'],multiplier,terms))) for r in rows]))


def search(rows,d,cap=3000):
    calls=0;trace=[];paths=[];base_loss=cached_loss(rows,1,());calls+=1
    baseline=dict(multiplier=1.,terms=[],loss=base_loss,penalized=base_loss,peak=response_peak(d,BodyResponseOptions()))
    gain_best=baseline;rich_best=baseline
    for mult in MULTIPLIERS:
        opts=options(mult,());peak=response_peak(d,opts)
        if peak>4 and mult!=1:
            trace.append(dict(multiplier=mult,terms=[],rejected='complete-response cap',peak=peak));continue
        value=cached_loss(rows,mult,());calls+=1
        current=dict(multiplier=mult,terms=[],loss=value,penalized=value,peak=peak)
        if value<gain_best['loss']:gain_best=current
        if value<rich_best['penalized']:rich_best=current
        path=[current]
        for stage in range(3):
            best=current
            for index in range(len(DICTIONARY)):
                if any(i==index for i,g in current['terms']):continue
                for gain in GAINS:
                    terms=[*current['terms'],(index,gain)]
                    # Only refine transfer peaks for a prospective improvement.
                    value=cached_loss(rows,mult,terms);calls+=1
                    if calls>cap:raise ValueError('Objective budget exhausted')
                    score=value+PENALTY*len(terms)
                    record=dict(multiplier=mult,terms=terms,loss=value,penalized=score)
                    if score<best['penalized']:
                        peak=response_peak(d,options(mult,terms));record['peak']=peak
                        if peak<=4:best=record
                        else:record['rejected']='complete-response cap'
                    trace.append(record)
            if best is current:break
            current=best;path.append(current)
            if (current['penalized'],len(current['terms']))<(rich_best['penalized'],len(rich_best['terms'])):rich_best=current
        paths.append(path)
        print('Multiplier',mult,'modes',len(current['terms']),'training',100*np.sqrt(current['loss']),flush=True)
    return dict(baseline=baseline,gain_only=gain_best,rich=rich_best),dict(objectiveCalls=calls,trace=trace,paths=paths)


def fit(out):
    p=protocol(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve previous fitting attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')))
    ctx=context(p);rows=note_rows(p,ctx,'fit');selected,trace=search(rows,ctx['definition'],p['budget']['objectiveCalls'])
    for record in selected.values():record['options']=options(record['multiplier'],record['terms']).payload()
    save(out/'training.json',trace);save(out/'frozen.json',selected)
    save(out/'fit-complete.json',dict(frozenHash=digest(out/'frozen.json'),trainingHash=digest(out/'training.json')))
    protocol(out)


def harmonic_motion(reference,predicted,note,f0):
    centers=note['start_frame']+np.arange(0,len(reference)-NFFT+1,HOP)+NFFT/2
    inside=f0[(f0[:,0]>=note['start_frame'])&(f0[:,0]<note['start_frame']+note['duration_frames'])]
    if len(inside)<2:return dict(available=False,reason='Insufficient within-note reference F0')
    hz=np.interp(centers,inside[:,0],inside[:,1]);valid=(centers>=inside[0,0])&(centers<=inside[-1,0])&(hz>0)
    right=np.clip(np.searchsorted(inside[:,0],centers),1,len(inside)-1);left=right-1
    valid &= (inside[left,1]>0)&(inside[right,1]>0)&((inside[right,0]-inside[left,0])<=.03*RATE)
    rz=abs(transform(reference))**2;qz=abs(transform(predicted))**2;freq=np.fft.rfftfreq(NFFT,1/RATE)
    ref=[];pred=[];times=[]
    for i,f in enumerate(hz):
        width=max(2*RATE/NFFT,.025*f)
        if not valid[i] or width*2>=f or 12*f+width>=RATE/2:continue
        mask=abs(freq[None,:]-np.arange(1,13)[:,None]*f)<=width
        ref.append(np.sqrt(mask@rz[i]));pred.append(np.sqrt(mask@qz[i]));times.append(float(centers[i]/RATE))
    if not ref:return dict(available=False,reason='No resolved harmonic frames')
    r=np.array(ref);q=np.array(pred);t=np.array(times);keep=(r*r).sum(axis=1)>=1e-4*np.max((r*r).sum(axis=1))
    r=r[keep];q=q[keep];t=t[keep]
    if len(r)<8 or t[-1]-t[0]<.20:return dict(available=False,reason='Fewer than 8 frames or 200ms center span',validFrames=len(r),totalFrames=len(centers))
    silent=int(np.sum(q.sum(axis=1)<=1e-30))
    r=r/np.maximum(r.sum(axis=1,keepdims=True),1e-30);q=q/np.maximum(q.sum(axis=1,keepdims=True),1e-30)
    rc=r-r.mean(axis=0);qc=q-q.mean(axis=0)
    return dict(available=True,validFrames=len(r),totalFrames=len(centers),silentPredictedFrames=silent,rmse=float(np.sqrt(np.mean((rc-qc)**2))),referenceMotion=float(np.sqrt(np.mean(rc*rc))),modelMotion=float(np.sqrt(np.mean(qc*qc))),times=t.tolist(),referenceShares=r.tolist(),modelShares=q.tolist())


def evaluate(out):
    import soundfile as sf
    p=protocol(out);f=source.read(out/'frozen.json');pin=source.read(out/'fit-complete.json')
    if digest(out/'frozen.json')!=pin['frozenHash'] or digest(out/'training.json')!=pin['trainingHash']:raise ValueError('Fit changed')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve previous evaluation attempt')
    save(out/'evaluation-started.json',pin)
    ctx=context(p);rows=note_rows(p,ctx,'validation');bands=ctx['injector'].inject(ReferenceBandAnalyzer);timbre=ctx['injector'].inject(InstrumentTimbreAnalyzer)
    f0=np.loadtxt(p['track']['f0']);f0[:,0]=np.rint(f0[:,0]*RATE)
    results={};waves={'reference':ctx['reference']};proofs={}
    for name,record in f.items():
        opts=BodyResponseOptions.parse(record['options']);cfg=config(opts);factory=get_injector(cfg()).inject(BowedInstrumentFactory)
        native=factory.create(ctx['definition']).process(ctx['resolved'],{},ctx['frames']).outputs['out']
        expected=combined(ctx['base'],ctx['body'],ctx['basis'],record['multiplier'],record['terms'])
        np.testing.assert_allclose(native,expected,rtol=0,atol=2e-14)
        base=config(opts,True)
        class Tiny(base):
            def get_block_options(self):return BlockOptions(137)
        replay=studio_replay(ctx['definition'],ctx['notes'],ctx['frames'],Tiny,out)
        np.testing.assert_array_equal(native,replay)
        if not np.isfinite(native).all() or abs(native[-240:]).max()>1e-8:raise ValueError('Invalid output or decay tail')
        y=native*ctx['gain'];waves[name]=y;details=[]
        for row in rows:
            ref=row['reference'];q=y[row['sl']];n=row['note']
            details.append(dict(noteId=n['index'],pitch=n['pitch'],startFrame=n['start_frame'],frames=len(ref),
                loss=loss(row['target'],power(transform(q))),percentile=bands.compare_samples(ref,q,sample_rate=RATE),
                harmonics=harmonic_motion(ref,q,n,f0),timbre=timbre.compare_steady(ref,q,sample_rate=RATE,fundamental_hz=n['hz'])))
        available=[r['harmonics'] for r in details if r['harmonics']['available']]
        results[name]=dict(score=100*np.sqrt(float(np.mean([r['loss'] for r in details]))),
            harmonicMotionRMSE=float(np.mean([r['rmse'] for r in available])) if available else None,harmonicNotes=len(available),notes=details)
        proofs[name]=dict(maxCacheError=float(abs(native-expected).max()),block137Exact=True,tailPeak=float(abs(native[-240:]).max()),factoryIdentity=factory.implementation_id,completeResponsePeak=response_peak(ctx['definition'],opts))
        save(out/(name+'-candidate.json'),dict(format='submediant.experimental-body-response',version=1,parent=None,model=ctx['seed'].payload(),response=opts.payload(),factoryIdentity=factory.implementation_id,qualification='Unparented effective acoustic correction; use BodyResponseRuntimeConfig; not an accepted native hierarchy leaf.'))
    # Flat counterfactual keeps the baseline model while dropping observed AM/pitch/contact movement.
    from submediant.bowed_performance import BowTechnique, BowedPerformer, BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode, BeatClock
    flat=tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in ctx['notes'])
    performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    resolved=performer.resolve(ctx['definition'],flat,(),BeatClock(120))
    flat_wave=get_injector(config(BodyResponseOptions())()).inject(BowedInstrumentFactory).create(ctx['definition']).process(resolved,{},ctx['frames']).outputs['out']*ctx['gain']
    flat_score=100*np.sqrt(float(np.mean([loss(r['target'],power(transform(flat_wave[r['sl']]))) for r in rows])))
    waves['flat-counterfactual']=flat_wave
    mask=np.zeros(ctx['frames'],dtype=bool)
    for r in rows:mask[r['sl']]=True
    target=np.sqrt(np.mean(ctx['reference'][mask]**2))
    gains={name:float(target/np.sqrt(np.mean(y[mask]**2))) for name,y in waves.items()}
    headroom=min(1.,.9/max(float(abs(w*gains[n]).max()) for n,w in waves.items()))
    order=['reference','baseline','gain_only','rich'];clips={}
    for name,y in waves.items():
        parts=[]
        for row in rows:
            clip=y[row['sl']].copy()*gains[name]*headroom
            edge=min(120,len(clip)//2);clip[:edge]*=np.linspace(0,1,edge);clip[-edge:]*=np.linspace(1,0,edge)
            parts.extend((clip,np.zeros(4800)))
        clips[name]=np.concatenate(parts)
        sf.write(out/(name+'-evaluation.wav'),clips[name],RATE,subtype='PCM_24')
        sl=slice(p['track']['start_frame'],p['track']['stop_frame'])
        sf.write(out/(name+'-phrase.wav'),y[sl]*gains[name]*headroom,RATE,subtype='PCM_24')
    sf.write(out/'comparison.wav',np.concatenate([v for n in order for v in (clips[n],np.zeros(12000))]),RATE,subtype='PCM_24')
    save(out/'evaluation.json',results);save(out/'proofs.json',proofs)
    save(out/'report.json',dict(scores={n:{k:v for k,v in r.items() if k!='notes'} for n,r in results.items()},training=f,flatCounterfactualScore=flat_score,
        listening=dict(order=order,rmsGains=gains,commonHeadroom=headroom,scope='Evaluation-note RMS matching for listening only; full phrases reuse these scalars. Not perceptual loudness equality.'),limits=p['limits'],license=p['license']))
    mechanism(out/'rich-candidate.json',out/'mechanism')
    plot(out,ctx['definition'],f,results)
    protocol(out);save(out/'complete.json',pins(out));print(json.dumps(source.read(out/'report.json'),indent=2),flush=True)


def mechanism(candidate,dest):
    """Replay a standalone candidate without corpus, reference, or optimizer access."""
    import soundfile as sf
    if dest.exists():raise ValueError('Use a new probe destination')
    raw=source.read(candidate)
    if set(raw)!={'format','version','parent','model','response','factoryIdentity','qualification'} or raw['format']!='submediant.experimental-body-response' or raw['version']!=1 or raw['parent'] is not None:raise ValueError('Invalid unparented response candidate')
    opts=BodyResponseOptions.parse(raw['response']);d=definition(parse_contact_candidate(canonical_json(raw['model'])))
    factory=get_injector(config(opts)()).inject(BowedInstrumentFactory)
    if factory.implementation_id!=raw['factoryIdentity']:raise ValueError('Candidate factory mismatch')
    dest.mkdir();body=ReducedBowedBody(d,opts)
    center=opts.modes[0].frequency/2 if opts.modes else 400.
    t=np.arange(3*RATE)/RATE;report={};waves={}
    for name,hz in [('stationary',np.full(len(t),center)),('vibrato',center*(1+.025*np.sin(2*np.pi*5*t)))]:
        phase=2*np.pi*np.cumsum(hz)/RATE
        x=sum(np.sin(h*phase)/h for h in range(1,9))*.1
        x[:1200]*=np.linspace(0,1,1200);x[-1200:]*=np.linspace(1,0,1200)
        y=x+body.process((),{'in':x},len(x)).outputs['out']
        np.testing.assert_array_equal(y,x+np.concatenate([b.outputs['out'] for b in body.audio_blocks((),{'in':x},len(x),BlockOptions(137))]))
        # Ignore attack/release in the controlled modulation diagnostic.
        sl=slice(RATE,2*RATE);f0=np.column_stack((np.arange(RATE),hz[sl]));n=dict(start_frame=0,duration_frames=RATE)
        report[name]=harmonic_motion(x[sl],y[sl],n,f0)
        waves[name+'-input']=x;waves[name+'-output']=y
    gain=min(1.,.9/max(abs(x).max() for x in waves.values()))
    for name,wave in waves.items():sf.write(dest/(name+'.wav'),wave*gain,RATE,subtype='PCM_24')
    save(dest/'report.json',dict(candidateHash=digest(candidate),centerHz=center,modulationHz=5,depthFraction=.025,commonGain=float(gain),measurements=report,scope='Synthetic transfer demonstration, no evidence of actual violin geometry. Input and output share pitch movement; changes in normalized harmonic movement arise in the response.'))


def plot(out,d,f,results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    names=['baseline','gain_only','rich'];labels=['Existing','Body gain','Richer response'];colors=['#666666','#537ea0','#b15f36']
    freq=np.geomspace(100,12000,4000)
    for name,label,color in zip(names,labels,colors):
        h=ReducedBowedBody(d,BodyResponseOptions.parse(f[name]['options'])).transfer(freq)
        axes[0,0].semilogx(freq,20*np.log10(np.maximum(abs(h),1e-12)),label=label,color=color)
    axes[0,0].set(title='Complete pitched-source response (contact path unchanged)',xlabel='Frequency (Hz)',ylabel='Magnitude (dB)');axes[0,0].legend()
    x=np.arange(3);axes[0,1].bar(x-.18,[100*np.sqrt(f[n]['loss']) for n in names],.36,label='Fit notes',color='#969696')
    axes[0,1].bar(x+.18,[results[n]['score'] for n in names],.36,label='Evaluation notes',color='#537ea0')
    axes[0,1].set(xticks=x,xticklabels=labels,title='Full-spectrum shape error; lower is better',ylabel='100 × Hellinger distance');axes[0,1].legend()
    ids=[r['noteId'] for r in results['baseline']['notes']]
    for name,label,color in zip(names,labels,colors):axes[1,0].plot(ids,[100*np.sqrt(r['loss']) for r in results[name]['notes']],'.-',label=label,color=color)
    axes[1,0].set(title='Previously examined, disjoint evaluation notes',xlabel='Annotated note ID',ylabel='100 × Hellinger distance');axes[1,0].legend()
    available=[r for r in results['rich']['notes'] if r['harmonics']['available']]
    if available:
        # Longest supported note, independent of whether the candidate improved.
        selected=max(available,key=lambda r:r['frames']);note=selected['noteId'];h=selected['harmonics'];t=np.array(h['times']);r=np.array(h['referenceShares']);k=int(np.argmax(np.std(r,axis=0)))
        axes[1,1].plot(t-t[0],r[:,k],color='black',label='Reference')
        for name,label,color in zip(names,labels,colors):
            item=next(v for v in results[name]['notes'] if v['noteId']==note)['harmonics']
            axes[1,1].plot(t-t[0],np.array(item['modelShares'])[:,k],color=color,label=label)
        axes[1,1].set(title=f'Note {note}, reference-most-variable harmonic H{k+1}',xlabel='Within-analysis time (s)',ylabel='Share of H1–H12 amplitude');axes[1,1].legend()
    else:axes[1,1].text(.1,.5,'No note meets harmonic-motion support requirements');axes[1,1].axis('off')
    fig.suptitle('Luthier: one URMP violin recording · frozen reference performance controls')
    fig.savefig(out/'body-response.png',dpi=160);plt.close(fig)


def audit(out):
    p=protocol(out,False)
    with zipfile.ZipFile(out/'source.zip') as z:
        for n,h in p['code'].items():
            if sha256(z.read(n)).hexdigest()!=h:raise ValueError('Source archive mismatch')
    for n,h in source.read(out/'complete.json').items():
        if digest(out/n)!=h:raise ValueError('Artifact changed '+n)
    print('Verified reduced body response experiment',out)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    reg=sub.add_parser('register');reg.add_argument('parent',type=Path);reg.add_argument('out',type=Path)
    probe=sub.add_parser('probe');probe.add_argument('candidate',type=Path);probe.add_argument('out',type=Path)
    for n in ('fit','evaluate','audit','run'):sub.add_parser(n).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='probe':mechanism(a.candidate,a.out)
    elif a.action=='fit':fit(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='audit':audit(a.out)
    else:fit(a.out);evaluate(a.out);audit(a.out)
