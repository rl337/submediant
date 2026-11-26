"""Luthier hollow-body hypotheses: direct balance, coupling and recording space."""
import argparse,json,zipfile
from dataclasses import asdict,replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import signal,optimize
from pyiv import get_injector
from scripts import luthier_body_response_study as prior
from scripts import bowed_source_response_study as source
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest,studio_replay
from submediant.luthier_body_response import BodyResponseOptions
from submediant.luthier_hollow_body import CavityProxy,HollowBodyOptions,HollowBowedBody,HollowBodyFactory,HollowBodyRuntimeConfig,ReflectionProxy
from submediant.bowed_dsp import BowedBodyFactory,BowedInstrumentFactory
from submediant.reference_energy_bands import ReferenceBandAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.audio_component import BlockOptions

RATE=24000
DIRECT=(1.,.75,.5,.25,0.)
GAINS=(-1.,-.5,-.25,.25,.5,1.)
UNC=tuple(CavityProxy(p,280,0,t,.25) for p in (420,500,580) for t in (.04,.12))
COUPLED=tuple(CavityProxy(p,a,k,t,r) for p in (420,500,580) for a in (240,280,320) for k in (.2,.4) for t in (.04,.12) for r in (.25,.75))
ROOMS=(ReflectionProxy('early',.08),ReflectionProxy('early',.2),ReflectionProxy('early',.4),ReflectionProxy('diffuse',.3))


class HollowStudyConfig(source.SourceStudyConfig):
    def get_hollow_body_options(self):return HollowBodyOptions()
    def configure(self):
        super().configure();self.register_instance(HollowBodyOptions,self.get_hollow_body_options());self.register(BowedBodyFactory,HollowBodyFactory,singleton=True)


def config(options,runtime=False):
    parent=HollowBodyRuntimeConfig if runtime else HollowStudyConfig
    class Selected(parent):
        def get_hollow_body_options(self):return options
    return Selected


def register(parent,out):
    if out.exists():raise ValueError('Use a new experiment directory')
    parent=parent.resolve();prior.audit(parent);p=prior.protocol(parent,False)
    base=BodyResponseOptions.parse(source.read(parent/'frozen.json')['rich']['options'])
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    inputs={**p['inputs'],**{str(parent/n):digest(parent/n) for n in ('complete.json','protocol.json','frozen.json','rich-candidate.json')}}
    diagnostic=HollowBodyOptions(base,.5,CavityProxy(500,280,.4,.12,.25),.5)
    value=dict(version=1,parent=str(parent),track=p['track'],roles=p['roles'],base=base.payload(),inputs=inputs,code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),license=p['license'],
        objective='hollow-body-v1: equal-note mean full-contained 2048-Hann/240-hop DC-Nyquist squared Hellinger; no per-note gain fit, no complexity penalty, no evaluation selection. Primary reporting remains reference-percentile.',
        selection='Strict training minimum per arm. All retain neutral. Direct winner feasible for uncoupled; uncoupled winner feasible for coupled. No global winner selected on evaluation. Fixed diagnostic preset separate from all searches.',
        direct=DIRECT,gains=GAINS,uncoupled=[asdict(c) for c in UNC],coupled=[asdict(c) for c in COUPLED],rooms=[asdict(r) for r in ROOMS],roomWet=(.1,.25,.5),diagnostic=diagnostic.payload(),
        controls='Same inherited reference AM/pitch/contact and source as prior run. Body driven only by pitched stem. Contact direct unchanged. Continuous state over full phrase; same14fit/10evaluationnotes. Original and flat diagnostics inherited from parent.',
        physical='M=I; K=[[wp²,-k wp wa],[-k wp wa,wa²]], damping diag(2ln1000/T60); plate drive wp². Output velocity proxy (-r vp+va)/wp. Positive-definite K and positive damping; no identified far-field pressure, dimensions or mechanical radiation efficiency. Peak-normalized signed response; record raw peak and discrete poles.',
        uncoupledControl='k=0 air unexcited: one-driven-mode control. Deduplicate air and radiation-weight variants after normalization; six effective shapes versus72 coupled shapes.',
        room='Separate external post-output controls: early reflections at12,19,31,43,59,73,89ms with nominal tap-weight decay(.08,.2,.4s); fixed seeded diffuse tail from30 to600ms, weight decay.3s. Not measured room IRs. Shape peak normalization; not instrument physics.',
        guard='Complete pitched-path response <=4, baseline always retained and measured. Continuous native/cache tolerance2e-14, exact137block replay; room is external deterministic convolution, not native instrument. finite outputs/tail. No fitted reverb interpretation from cropped sustain.',
        budget=dict(objectiveCalls=3000,shapeFilters=82,nativeRenders=30),stop='Fixed grid only; fail on hash changes, nonfinite data, parity, transfer guard or budget. No post-evaluation tuning.',
        limits=[*p['limits'],'Prior richer seed was fitted on same training and examined evaluation notes; all are development data.','Existing low resonances already approximate some body behavior: an additive improvement does not establish previously absent cavity physics.','Changing pitched direct coefficient also changes pitched/contact balance. Ratios reported; not physical radiation fractions.','Coupled search has more shapes than uncoupled. Improvement alone cannot distinguish it from an equivalent general transfer filter.','Peak normalization removes absolute radiation efficiency; damping settings are uncoupled hypotheses, not assembled measured T60.','Room effects are alternative recording-chain hypotheses, never absorbed into instrument hierarchy.'])
    save(out/'protocol.json',value);save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered hollow-body comparison',len(UNC),'uncoupled',len(COUPLED),'coupled shapes',flush=True)


protocol=prior.protocol


def context(p):
    ctx=prior.context(p);base=HollowBodyOptions(BodyResponseOptions.parse(p['base']))
    factory=get_injector(config(base)()).inject(BowedInstrumentFactory)
    outputs=factory.create(ctx['definition']).process(ctx['resolved'],{},ctx['frames']).outputs
    ctx['old']=ctx['base'];ctx['base']=outputs['out'];level=ctx['definition'].level.as_dsp_float()
    ctx['drive']=outputs['pitched']*level;ctx['contact']=outputs['bite']*level;ctx['baseOptions']=base
    ctx['baselineBody']=outputs['body']*level
    np.testing.assert_allclose(ctx['base'],ctx['drive']+ctx['contact']+ctx['baselineBody'],rtol=0,atol=2e-14)
    return ctx


def rows_for(p,ctx,role):
    rows=[]
    for n in p['track']['notes']:
        if n['index'] not in p['roles'][role]:continue
        a=n['start_frame'];b=a+n['duration_frames'];sl=slice(a,b)
        if not p['track']['start_frame']<=a<b<=p['track']['stop_frame']:raise ValueError('Note not contained')
        rows.append(dict(note=n,sl=sl,reference=ctx['reference'][sl],target=prior.power(prior.transform(ctx['reference'][sl])),base=prior.transform(ctx['base'][sl]),drive=prior.transform(ctx['drive'][sl])))
    return rows


def curve_peak(body):
    modes=[*body.definition.profile.modes,*body.hollow.base.modes]
    if body.hollow.cavity:
        c=body.hollow.cavity
        # Include warped assembled pole frequencies and linewidth neighborhoods.
        poles=signal.sos2zpk(body.cavity_sos)[1]
        centers=[abs(np.angle(x))*RATE/(2*np.pi) for x in poles]
    else:centers=[]
    f=np.unique(np.clip(np.concatenate([np.linspace(0,12000,8193),*[m.frequency+np.arange(-8,9)*np.log(1000)/(2*np.pi*m.t60) for m in modes],*[v+np.arange(-8,9)*5 for v in centers]]),0,12000))
    values=abs(body.transfer(f));peak=float(values.max())
    for i in np.where((values[1:-1]>values[:-2])&(values[1:-1]>values[2:]))[0]+1:
        opt=optimize.minimize_scalar(lambda x:-float(abs(body.transfer(np.array([x]))[0])),bounds=(f[i-1],f[i+1]),method='bounded')
        peak=max(peak,-float(opt.fun))
    return peak


def score(rows,direct=1.,basis=None,gain=0.):
    losses=[]
    for i,r in enumerate(rows):
        z=r['base'] if direct==1 else r['base']+(direct-1)*r['drive']
        if basis is not None:z=z+gain*basis[i]
        losses.append(prior.loss(r['target'],prior.power(z)))
    return float(np.mean(losses))


def fit(out):
    p=protocol(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve fitting attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')))
    ctx=context(p);rows=rows_for(p,ctx,'fit');base=ctx['baseOptions'];calls=1;trace=[]
    neutral=dict(options=base.payload(),loss=score(rows),pitchedPeak=curve_peak(HollowBowedBody(ctx['definition'],base)),capStatus='baseline retained')
    diagnostic_peak=curve_peak(HollowBowedBody(ctx['definition'],HollowBodyOptions.parse(p['diagnostic'])))
    if diagnostic_peak>4:raise ValueError('Preregistered diagnostic exceeds pitched-path cap')
    frozen=dict(baseline=neutral);best=neutral
    for d in p['direct']:
        opts=replace(base,direct_gain=d);value=score(rows,d);calls+=1;record=dict(options=opts.payload(),loss=value,capStatus='not improving')
        if value<best['loss']:
            peak=curve_peak(HollowBowedBody(ctx['definition'],opts));record.update(pitchedPeak=peak,capStatus='passed' if peak<=4 else 'rejected')
            if peak<=4:best=record
        trace.append(dict(arm='direct',**record))
    frozen['direct']=best
    for arm in ('uncoupled','coupled'):
        best=frozen['direct' if arm=='uncoupled' else 'uncoupled']
        for index,raw in enumerate(p[arm]):
            c=CavityProxy(**raw);sos,evidence=c.compile();wave=signal.sosfilt(sos,ctx['drive']);basis=[prior.transform(wave[r['sl']]) for r in rows]
            for d in p['direct']:
                for gain in p['gains']:
                    opts=HollowBodyOptions(base.base,d,c,gain);value=score(rows,d,basis,gain);calls+=1
                    if calls>p['budget']['objectiveCalls']:raise ValueError('Objective cap exhausted')
                    record=dict(options=opts.payload(),loss=value,capStatus='not improving')
                    if value<best['loss']:
                        peak=curve_peak(HollowBowedBody(ctx['definition'],opts));record.update(pitchedPeak=peak,capStatus='passed' if peak<=4 else 'rejected',cavityEvidence=evidence)
                        if peak<=4:best=record
                    trace.append(dict(arm=arm,shapeIndex=index,**record))
        frozen[arm]=best;print(arm,'training',100*np.sqrt(best['loss']),best['options'],flush=True)
    for kind in ('early','diffuse'):
        best=dict(neutral,room=asdict(ReflectionProxy(kind,.3 if kind=='diffuse' else .2,0)))
        for raw in p['rooms']:
            if raw['kind']!=kind:continue
            proxy=ReflectionProxy(**raw);reflection=signal.fftconvolve(ctx['base'],proxy.impulse(),mode='full')[:ctx['frames']]
            basis=[prior.transform(reflection[r['sl']]) for r in rows]
            for wet in p['roomWet']:
                value=score(rows,basis=basis,gain=wet);calls+=1
                ir_bound=proxy.peak_upper_bound()
                bound=neutral['pitchedPeak']*(1+wet*ir_bound)
                record=dict(options=base.payload(),room=asdict(replace(proxy,wet=wet)),loss=value,irPeakUpperBound=ir_bound,pitchedPeakBoundUsingMeasuredBaseline=bound,capStatus='passed' if bound<=4 else 'rejected')
                if bound<=4 and value<best['loss']:best=record
                trace.append(dict(arm=kind,**record))
        frozen[kind]=best;print(kind,'training',100*np.sqrt(best['loss']),best['room'],flush=True)
    def mechanism(record):
        if 'room' in record:return record['room']['kind'] if record['room']['wet'] else 'unchanged'
        options=record['options'];c=options['cavity']
        return ('coupled' if c['coupling'] else 'uncoupled') if c else ('direct balance' if options['direct_gain']!=1 else 'unchanged')
    frozen={name:dict(record,searchClass=name,selectedMechanism=mechanism(record)) for name,record in frozen.items()}
    save(out/'training.json',dict(calls=calls,shapeFilters=len(UNC)+len(COUPLED)+len(ROOMS),diagnosticPeak=diagnostic_peak,trace=trace))
    save(out/'frozen.json',frozen);save(out/'fit-complete.json',dict(frozenHash=digest(out/'frozen.json'),trainingHash=digest(out/'training.json')));protocol(out)


def evaluate(out):
    import soundfile as sf
    p=protocol(out);pins=source.read(out/'fit-complete.json')
    if digest(out/'frozen.json')!=pins['frozenHash'] or digest(out/'training.json')!=pins['trainingHash']:raise ValueError('Fit changed')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json',pins);frozen=source.read(out/'frozen.json');ctx=context(p);rows=rows_for(p,ctx,'validation')
    f0=np.loadtxt(p['track']['f0']);f0[:,0]=np.rint(f0[:,0]*RATE)
    bands=ctx['injector'].inject(ReferenceBandAnalyzer);timbre=ctx['injector'].inject(InstrumentTimbreAnalyzer)
    waves={'reference':ctx['reference'],'original':ctx['old']*ctx['gain']};results={};proofs={}
    arms={**frozen,'fixed-diagnostic':dict(options=p['diagnostic'],qualification='Preregistered listening diagnostic, never a selected winner')}
    for name,record in arms.items():
        opts=HollowBodyOptions.parse(record['options']);factory=get_injector(config(opts)()).inject(BowedInstrumentFactory)
        outputs=factory.create(ctx['definition']).process(ctx['resolved'],{},ctx['frames']).outputs;native=outputs['out']
        expected=ctx['base'].copy() if opts.direct_gain==1 else ctx['base']+(opts.direct_gain-1)*ctx['drive']
        extra=np.zeros(ctx['frames'])
        if opts.cavity:
            sos,evidence=opts.cavity.compile();extra=opts.cavity_gain*signal.sosfilt(sos,ctx['drive']);expected=expected+extra
        np.testing.assert_allclose(native,expected,rtol=0,atol=2e-14)
        level=ctx['definition'].level.as_dsp_float();np.testing.assert_array_equal(outputs['bite']*level,ctx['contact'])
        runtime=config(opts,True)
        class Tiny(runtime):
            def get_block_options(self):return BlockOptions(137)
        replay=studio_replay(ctx['definition'],ctx['notes'],ctx['frames'],Tiny,out);np.testing.assert_array_equal(native,replay)
        if not np.isfinite(native).all() or abs(native[-240:]).max()>1e-8:raise ValueError('Invalid native output/tail')
        pre_room=native
        if 'room' in record:
            room=ReflectionProxy(**record['room']);native=room.apply(native)
            np.testing.assert_array_equal(native,room.apply(replay))
            if not np.isfinite(native).all() or abs(native[-240:]).max()>1e-8:raise ValueError('Invalid room output/tail')
        y=native*ctx['gain'];waves[name]=y;details=[]
        for r in rows:
            n=r['note'];ref=r['reference'];q=y[r['sl']];sl=r['sl'];direct=ctx['drive'][sl]*opts.direct_gain;body=ctx['baselineBody'][sl]+extra[sl];contact=ctx['contact'][sl]
            powers={k:float(prior.power(prior.transform(v)).sum()) for k,v in [('direct',direct),('body',body),('contact',contact)]}
            percentile=bands.compare_samples(ref,q,sample_rate=RATE)
            details.append(dict(noteId=n['index'],pitch=n['pitch'],loss=prior.loss(r['target'],prior.power(prior.transform(q))),percentile=percentile,
                harmonic=prior.harmonic_motion(ref,q,n,f0),timbre=timbre.compare_steady(ref,q,sample_rate=RATE,fundamental_hz=n['hz']),branchPowers=powers))
        supported=[v['harmonic'] for v in details if v['harmonic']['available']]
        total={k:float(np.mean([r['branchPowers'][k] for r in details])) for k in ('direct','body','contact')}
        results[name]=dict(percentileError=100*np.sqrt(float(np.mean([sum(b['squaredDiscrepancy'] for b in r['percentile']['bands'])/r['percentile']['reference']['totalPower'] for r in details]))),
            shapeError=100*np.sqrt(float(np.mean([r['loss'] for r in details]))),harmonicMotionRMSE=float(np.mean([r['rmse'] for r in supported])) if supported else None,harmonicNotes=len(supported),
            directToBodyPower=total['direct']/total['body'] if total['body']>1e-30 else None,directToContactPower=total['direct']/total['contact'] if total['contact']>1e-30 else None,
            notes=details,qualification='Branch ratios before room; correlated powers are not fractions of mixed energy. Harmonic coverage depends only on reference.')
        proofs[name]=dict(maxCacheError=float(abs(pre_room-expected).max()),nativeBlock137Exact=True,contactUnchanged=True,roomExternal='room' in record,pitchedPeak=curve_peak(HollowBowedBody(ctx['definition'],opts)),factoryIdentity=factory.implementation_id)
        save(out/(name+'-candidate.json'),dict(format='submediant.experimental-hollow-response',version=1,parent=None,model=ctx['seed'].payload(),options=opts.payload(),room=record.get('room'),factoryIdentity=factory.implementation_id,qualification='Effective unparented body proxy; room separate recording-chain hypothesis, not instrument.'))
        print(name,'evaluation',results[name]['percentileError'],results[name]['shapeError'],flush=True)
    # Audit schema identity across all candidates for every note.
    for name,record in results.items():
        for a,b in zip(results['baseline']['notes'],record['notes']):
            if a['percentile']['schemaId']!=b['percentile']['schemaId']:raise ValueError('Reference partition changed')
    mask=np.zeros(ctx['frames'],dtype=bool)
    for r in rows:mask[r['sl']]=True
    target=np.sqrt(np.mean(ctx['reference'][mask]**2));gains={n:float(target/np.sqrt(np.mean(y[mask]**2))) for n,y in waves.items()}
    headroom=min(1.,.9/max(float(abs(y*gains[n]).max()) for n,y in waves.items()));clips={}
    for name,y in waves.items():
        parts=[]
        for r in rows:
            clip=y[r['sl']].copy()*gains[name]*headroom;edge=min(120,len(clip)//2);clip[:edge]*=np.linspace(0,1,edge);clip[-edge:]*=np.linspace(1,0,edge);parts.extend((clip,np.zeros(4800)))
        clips[name]=np.concatenate(parts);sf.write(out/(name+'-evaluation.wav'),clips[name],RATE,subtype='PCM_24')
        sl=slice(p['track']['start_frame'],p['track']['stop_frame']);sf.write(out/(name+'-phrase.wav'),y[sl]*gains[name]*headroom,RATE,subtype='PCM_24')
    orders=dict(body=['reference','baseline','direct','uncoupled','coupled'],space=['reference','baseline','early','diffuse'],diagnostic=['reference','baseline','fixed-diagnostic'])
    for name,order in orders.items():sf.write(out/(name+'-comparison.wav'),np.concatenate([part for n in order for part in (clips[n],np.zeros(12000))]),RATE,subtype='PCM_24')
    gap_report=gaps(p,ctx,waves)
    save(out/'evaluation.json',results);save(out/'proofs.json',proofs);save(out/'report.json',dict(scores={n:{k:v for k,v in r.items() if k!='notes'} for n,r in results.items()},frozen=frozen,
        listening=dict(orders=orders,rmsGains=gains,headroom=headroom,scope='Evaluation-note RMS matching only for listening. Full phrases reuse those scalars; no per-note normalization.'),gaps=gap_report,
        flatCounterfactual=dict(parent=str(Path(p['parent'])/'report.json'),shapeError=source.read(Path(p['parent'])/'report.json')['flatCounterfactualScore'],scope='Inherited original model flat-performance diagnostic; not retuned.'),limits=p['limits'],license=p['license']))
    plots(out,ctx,frozen,results)
    protocol(out);save(out/'complete.json',prior.pins(out))


def gaps(p,ctx,waves):
    spans=[];notes=p['track']['notes']
    for a,b in zip(notes,notes[1:]):
        start=a['start_frame']+a['duration_frames']+480;stop=b['start_frame']-480
        if stop-start>=2048 and start>=p['track']['start_frame'] and stop<=p['track']['stop_frame']:spans.append((start,stop))
    if not spans:return dict(available=False,reason='No inter-note gap supports a 2048-frame window after20ms edge guards; no real-decay inference.')
    return dict(available=True,spans=spans,rms={n:[float(np.sqrt(np.mean(x[a:b]**2))) for a,b in spans] for n,x in waves.items()},qualification='Descriptive only: annotation/room/body tails confounded, not fitted T60.')


def plots(out,ctx,frozen,results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names=list(frozen);labels=['Baseline','Direct','Uncoupled','Coupled','Early refl.','Diffuse tail']
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained');x=np.arange(len(names))
    axes[0,0].bar(x,[results[n]['percentileError'] for n in names]);axes[0,0].set(xticks=x,xticklabels=labels,title='Reference-percentile magnitude error',ylabel='Error relative to reference (%)')
    axes[0,1].bar(x,[results[n]['shapeError'] for n in names]);axes[0,1].set(xticks=x,xticklabels=labels,title='Full-spectrum shape error',ylabel='100 × Hellinger distance')
    f=np.geomspace(100,6000,4000)
    for name in ('baseline','direct','uncoupled','coupled'):
        h=HollowBowedBody(ctx['definition'],HollowBodyOptions.parse(frozen[name]['options'])).transfer(f)
        axes[1,0].semilogx(f,20*np.log10(np.maximum(abs(h),1e-10)),label=name)
    axes[1,0].set(title='Complete pitched-path response; contact unchanged',xlabel='Frequency (Hz)',ylabel='Magnitude (dB)');axes[1,0].legend()
    for name in ('baseline','direct','uncoupled','coupled'):
        axes[1,1].plot([r['noteId'] for r in results[name]['notes']],[100*np.sqrt(r['loss']) for r in results[name]['notes']],'.-',label=name)
    axes[1,1].set(title='Disjoint, previously examined evaluation notes',xlabel='Note ID',ylabel='100 × Hellinger distance');axes[1,1].legend()
    fig.suptitle('Luthier hollow-body hypotheses · frozen performance controls · no promotion')
    fig.savefig(out/'hollow-body.png',dpi=160);plt.close(fig)


def main(arguments=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    for n in ('fit','evaluate','audit','run'):sub.add_parser(n).add_argument('out',type=Path)
    a=p.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='fit':fit(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='audit':prior.audit(a.out)
    else:fit(a.out);evaluate(a.out);prior.audit(a.out)
