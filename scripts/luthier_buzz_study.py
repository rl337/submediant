"""Registered component isolation for shared violin buzz and contact static."""
import argparse,json,zipfile
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import numpy as np
import soundfile as sf
from pyiv import get_injector
from scripts import luthier_hollow_study as hollow
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest,studio_replay
from submediant.luthier_hollow_body import HollowBodyOptions
from submediant.bowed_physics import definition
from submediant.bowed_equipment import LEVEL
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.reference_energy_bands import ReferenceBandAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.audio_component import BlockOptions

RATE=24000
N=2048
HOP=240
read=hollow.source.read
prior=hollow.prior


def register(parent,out):
    if out.exists():raise ValueError('Use a new study directory')
    parent=parent.resolve();prior.audit(parent);p=prior.protocol(parent,False);f=read(parent/'frozen.json')
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    inputs={**p['inputs'],**{str(parent/n):digest(parent/n) for n in ('protocol.json','complete.json','frozen.json','report.json')}}
    save(out/'protocol.json',dict(version=1,parent=str(parent),track=p['track'],roles=p['roles'],base=p['base'],options={k:f[k]['options'] for k in ('baseline','coupled')},
        inputs=inputs,code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),license=p['license'],
        calibration='Only training14notes: ideal contact multiplier sqrt(equal-note coupled-tonal mean-square / baseline-tonal mean-square). Quantize native bite to its existing0.001 grid, freeze actual/ideal ratios before evaluation. No tone fitting or candidate selection.',
        arms=['pitched-only','baseline-tonal','baseline-full','coupled-tonal','coupled-full','coupled-rebalanced'],
        spectral='Interior2048Hann/240hop fullwindows after60msattack/before40msrelease. ReferenceF0 spans each window, finite50–2000Hz, maxgap30ms. Harmonic intervals [h minF0-2bins,h maxF0+2bins], union throughNyquist. H>=6 excludes H1-5 overlap; denominator full power. Also650–7300Hz off-harmonic power/fraction. Record union coverage/overlap; off-harmonic is not synonymous with noise.',
        listening='First6seconds, mixedfit/evalnotes. Primary toggles all use prior baseline gain; secondary coupled toggles use prior coupled gain, fixed across mute/rebalance; RMSmatched source comparison separate. Contact-only retains actual contribution, never amplified to reference RMS.',
        controls='Same frozen timing/pitch/AM/contact tags and source/body options. Contact is existing650–7300Hz Gaussian branch. No pulse-copy import, source retuning or accepted changes.',
        budget=dict(nativeRenders=24),stop='Fail on changed pins, nonfinite/nearzero calibration, native reconstruction/parity errors. Fixed diagnostics, no optimization.',
        limits=[*p['limits'],'Coupled candidate previously worsened evaluation; this is causal isolation, not an attempt to promote it.','Shared periodic source may sound buzzy independent of Gaussian contact. Spectral metrics do not substitute for listening.','Contact scaling preserves separate stem-power ratio approximately after native parameter quantization, not perceptual noise level.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def context(p):
    ctx=hollow.context(p);waves={};stems={};proofs={}
    for name in ('baseline','coupled'):
        opts=HollowBodyOptions.parse(p['options'][name]);factory=get_injector(hollow.config(opts)()).inject(BowedInstrumentFactory)
        d=ctx['definition'];o=factory.create(d).process(ctx['resolved'],{},ctx['frames']).outputs;level=d.level.as_dsp_float()
        pitched=o['pitched']*level;body=o['body']*level;contact=o['bite']*level
        tonal=pitched+body;np.testing.assert_allclose(o['out'],tonal+contact,rtol=0,atol=2e-14)
        if stems:np.testing.assert_array_equal(contact,stems['baseline']['contact']);np.testing.assert_array_equal(pitched,stems['baseline']['pitched'])
        muted=definition(replace(ctx['seed'],bite=0));native_muted=factory.create(muted).process(ctx['resolved'],{},ctx['frames']).outputs['out']
        np.testing.assert_allclose(native_muted,tonal,rtol=0,atol=2e-14)
        stems[name]=dict(pitched=pitched,body=body,contact=contact,tonal=native_muted)
        waves[name+'-full']=o['out'];waves[name+'-tonal']=native_muted
        proofs[name]=dict(nativeMuteError=float(abs(native_muted-tonal).max()),fullReconstructionError=float(abs(o['out']-tonal-contact).max()))
    waves['pitched-only']=stems['baseline']['pitched'];ctx.update(waves=waves,stems=stems,proofs=proofs)
    return ctx


def note_power(x,p,role):
    values=[]
    for n in p['track']['notes']:
        if n['index'] in p['roles'][role]:
            a=n['start_frame'];b=a+n['duration_frames'];values.append(float(np.mean(x[a:b]**2)))
    value=float(np.mean(values))
    if not np.isfinite(value) or value<=1e-30:raise ValueError('Negligible or invalid calibration power')
    return value


def calibrate(out):
    p=prior.protocol(out)
    if (out/'calibration-started.json').exists():raise ValueError('Preserve calibration attempt')
    save(out/'calibration-started.json',dict(protocolHash=digest(out/'protocol.json')))
    ctx=context(p);a=note_power(ctx['stems']['baseline']['tonal'],p,'fit');b=note_power(ctx['stems']['coupled']['tonal'],p,'fit');noise=note_power(ctx['stems']['baseline']['contact'],p,'fit')
    ideal=float(np.sqrt(b/a));old=ctx['definition'].bite.as_dsp_float()
    if old<=0:raise ValueError('No baseline contact contribution to rebalance')
    bite=LEVEL.quantized(old*ideal).as_dsp_float();actual=bite/old
    save(out/'frozen.json',dict(baselineTonalPower=a,coupledTonalPower=b,contactPower=noise,idealMultiplier=ideal,actualMultiplier=actual,oldBite=old,newBite=bite,baselineNoiseToTone=noise/a,rebalancedNoiseToTone=actual*actual*noise/b))
    save(out/'calibration-complete.json',dict(frozenHash=digest(out/'frozen.json')));prior.protocol(out)


def pitch_span(track,start,end):
    inside=track[(track[:,0]>=start)&(track[:,0]<=end),1]
    values=np.r_[inside,np.interp([start,end],track[:,0],track[:,1])]
    return float(values.min()),float(values.max())


def interior_spectra(reference,predicted,note,f0):
    """Reference-only harmonic union masks; show ambiguous overlaps explicitly."""
    first=note['start_frame']+1440;stop=note['start_frame']+note['duration_frames']-960
    freq=np.fft.rfftfreq(N,1/RATE);contact_band=(freq>=650)&(freq<=7300);window=np.hanning(N)
    rows=[];possible=0
    for start in range(first,stop-N+1,HOP):
        possible+=1;end=start+N
        track=f0[(f0[:,0]>=start-HOP)&(f0[:,0]<=end+HOP)&(f0[:,0]>=note['start_frame'])&(f0[:,0]<note['start_frame']+note['duration_frames'])]
        if len(track)<3 or not np.isfinite(track).all() or track[0,0]>start or track[-1,0]<end or np.any(track[:,1]<50) or np.any(track[:,1]>2000) or np.max(np.diff(track[:,0]))>.03*RATE:continue
        lo,hi=pitch_span(track,start,end)
        h=np.arange(1,int(np.floor((12000+2*RATE/N)/lo))+1)
        mask=(freq[None,:]>=h[:,None]*lo-2*RATE/N)&(freq[None,:]<=h[:,None]*hi+2*RATE/N)
        union=mask.any(axis=0);low=mask[h<=5].any(axis=0);high=union&~low;off=~union
        measurements={}
        for name,x in [('reference',reference),('predicted',predicted)]:
            power=abs(np.fft.rfft(x[start:end]*window))**2;power[1:-1]*=2
            power/=N*float(np.sum(window*window))
            measurements[name]=dict(total=float(power.sum()),off=float(power[off].sum()),high=float(power[high].sum()),contactBand=float(power[contact_band].sum()),contactOff=float(power[contact_band&off].sum()))
        rows.append(dict(startFrame=start,stopFrame=end,harmonicMaskFraction=float(np.mean(union)),overlapBinFraction=float(np.mean(mask.sum(axis=0)>1)),**measurements))
    if not rows:return dict(available=False,reason='Insufficient complete interior windows or valid F0 support',possibleWindows=possible,validWindows=0)
    peak=max(r['reference']['total'] for r in rows)
    if peak<=1e-30:return dict(available=False,reason='Silent reference interior',possibleWindows=possible,validWindows=0)
    rows=[r for r in rows if r['reference']['total']>=peak*1e-4]
    totals={name:{k:float(np.mean([r[name][k] for r in rows])) for k in ('total','off','high','contactBand','contactOff')} for name in ('reference','predicted')}
    for name,t in totals.items():
        t.update(offFraction=t['off']/t['total'] if t['total']>1e-30 else None,highHarmonicFraction=t['high']/t['total'] if t['total']>1e-30 else None,
            contactOffFraction=t['contactOff']/t['contactBand'] if t['contactBand']>1e-30 else None,offRelativeToReferenceTotal=t['off']/totals['reference']['total'])
    intervals=sorted((r['startFrame'],r['stopFrame']) for r in rows);covered=0;last=-1
    for a,b in intervals:covered+=max(0,b-max(a,last));last=max(last,b)
    return dict(available=True,possibleWindows=possible,validWindows=len(rows),uniqueSeconds=covered/RATE,meanMaskFraction=float(np.mean([r['harmonicMaskFraction'] for r in rows])),meanOverlapFraction=float(np.mean([r['overlapBinFraction'] for r in rows])),summary=totals,windows=rows)


def evaluate(out):
    p=prior.protocol(out);f=read(out/'frozen.json')
    if digest(out/'frozen.json')!=read(out/'calibration-complete.json')['frozenHash']:raise ValueError('Calibration changed')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json',dict(frozenHash=digest(out/'frozen.json')))
    ctx=context(p);opts=HollowBodyOptions.parse(p['options']['coupled']);d=definition(replace(ctx['seed'],bite=f['newBite']));factory=get_injector(hollow.config(opts)()).inject(BowedInstrumentFactory)
    rebalanced=factory.create(d).process(ctx['resolved'],{},ctx['frames']).outputs['out'];expected=ctx['stems']['coupled']['tonal']+f['actualMultiplier']*ctx['stems']['coupled']['contact']
    np.testing.assert_allclose(rebalanced,expected,rtol=0,atol=2e-14);ctx['waves']['coupled-rebalanced']=rebalanced
    runtime=hollow.config(opts,True)
    class Tiny(runtime):
        def get_block_options(self):return BlockOptions(137)
    replay=studio_replay(d,ctx['notes'],ctx['frames'],Tiny,out);np.testing.assert_array_equal(rebalanced,replay)
    proofs=dict(ctx['proofs'],rebalanced=dict(nativeCacheError=float(abs(rebalanced-expected).max()),block137Exact=True,model=replace(ctx['seed'],bite=f['newBite']).payload(),options=opts.payload()))
    analyzer=ctx['injector'].inject(ReferenceBandAnalyzer);timbre=ctx['injector'].inject(InstrumentTimbreAnalyzer);rows=hollow.rows_for(p,ctx,'validation');f0=np.loadtxt(p['track']['f0']);f0[:,0]=np.rint(f0[:,0]*RATE)
    waves={name:x*ctx['gain'] for name,x in ctx['waves'].items()};results={}
    for name,y in waves.items():
        details=[]
        for row in rows:
            n=row['note'];sl=row['sl'];ref=ctx['reference'][sl];q=y[sl]
            details.append(dict(noteId=n['index'],pitch=n['pitch'],loss=prior.loss(row['target'],prior.power(prior.transform(q))),percentile=analyzer.compare_samples(ref,q,sample_rate=RATE),timbre=timbre.compare_steady(ref,q,sample_rate=RATE,fundamental_hz=n['hz']),interior=interior_spectra(ctx['reference'],y,n,f0)))
        valid=[r['interior'] for r in details if r['interior']['available']]
        aggregate={who:{k:float(np.mean([r['summary'][who][k] for r in valid])) for k in ('offFraction','highHarmonicFraction','contactOffFraction','offRelativeToReferenceTotal')} for who in ('reference','predicted')} if valid else None
        results[name]=dict(percentileError=100*np.sqrt(float(np.mean([sum(b['squaredDiscrepancy'] for b in r['percentile']['bands'])/r['percentile']['reference']['totalPower'] for r in details]))),shapeError=100*np.sqrt(float(np.mean([r['loss'] for r in details]))),interiorNotes=len(valid),interiorSeconds=sum(r['uniqueSeconds'] for r in valid),interior=aggregate,notes=details)
    waves={'reference':ctx['reference'],**waves,'contact-only':ctx['stems']['baseline']['contact']*ctx['gain']}
    old=read(Path(p['parent'])/'report.json')['listening']['rmsGains'];baseline_gain=old['baseline'];coupled_gain=old['coupled']
    sl=slice(p['track']['start_frame'],p['track']['start_frame']+6*RATE)
    orders={'baseline-toggle':['reference','baseline-full','baseline-tonal'],'coupled-toggle':['reference','coupled-full','coupled-rebalanced','coupled-tonal'],
            'source-isolation':['reference','pitched-only','baseline-tonal','baseline-full']}
    active=np.zeros(ctx['frames'],dtype=bool)
    for r in rows:active[r['sl']]=True
    target=np.sqrt(np.mean(ctx['reference'][active]**2));rms={name:float(target/np.sqrt(np.mean(y[active]**2))) for name,y in waves.items() if name!='contact-only'}
    manifests={}
    for mode in ('fixed','original-coupled-level','rms-matched'):
        gains={n:(1. if n=='reference' else rms[n] if mode=='rms-matched' and n!='contact-only' else coupled_gain if mode=='original-coupled-level' and n.startswith('coupled') else baseline_gain) for n in waves}
        headroom=min(1.,.9/max(float(abs(y[sl]*gains[n]).max()) for n,y in waves.items()));clips={}
        for name,y in waves.items():
            clip=y[sl].copy()*gains[name]*headroom;clip[-120:]*=np.linspace(1,0,120);clips[name]=clip
            sf.write(out/(mode+'-'+name+'.wav'),clip,RATE,subtype='PCM_24')
        for name,order in orders.items():sf.write(out/(mode+'-'+name+'.wav'),np.concatenate([v for n in order for v in (clips[n],np.zeros(12000))]),RATE,subtype='PCM_24')
        manifests[mode]=dict(gains=gains,headroom=headroom,orders=orders)
    for name,y in waves.items():sf.write(out/(name+'-full-phrase.wav'),y[p['track']['start_frame']:p['track']['stop_frame']],RATE,subtype='FLOAT')
    save(out/'evaluation.json',results);save(out/'proofs.json',proofs);save(out/'report.json',dict(calibration=f,scores={n:{k:v for k,v in r.items() if k!='notes'} for n,r in results.items()},listening=manifests,limits=p['limits'],license=p['license']))
    plot(out,results);contact_trace(out,p,ctx,f);prior.protocol(out);save(out/'complete.json',prior.pins(out));print(json.dumps(read(out/'report.json')['scores'],indent=2))


def contact_trace(out,p,ctx,f):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    a=p['track']['start_frame'];starts=np.arange(a,a+6*RATE-N+1,HOP);times=(starts+N/2-a)/RATE;data={}
    for name,gain in [('baseline',1.),('coupled',1.),('rebalanced',f['actualMultiplier'])]:
        key='baseline' if name=='baseline' else 'coupled';tone=ctx['stems'][key]['tonal'];noise=ctx['stems'][key]['contact']*gain
        tp=np.array([np.mean(tone[s:s+N]**2) for s in starts]);npow=np.array([np.mean(noise[s:s+N]**2) for s in starts]);valid=tp>1e-4*tp.max()
        db=np.full(len(times),np.nan);db[valid]=10*np.log10(np.maximum(npow[valid],1e-30)/tp[valid]);data[name]=[float(x) if np.isfinite(x) else None for x in db]
    fig,ax=plt.subplots(figsize=(10,4),layout='constrained')
    for name,values in data.items():ax.plot(times,[np.nan if x is None else x for x in values],label=name)
    ax.set(title='Known synthetic contact stem relative to tonal stem',xlabel='Time in six-second listening excerpt (s)',ylabel='Contact / tonal power (dB)');ax.legend();fig.savefig(out/'contact-balance.png',dpi=150);plt.close(fig)
    save(out/'contact-trace.json',dict(times=times.tolist(),ratiosDb=data,windowFrames=N,hopFrames=HOP,qualification='Known model stems, not measured reference noise. Equal overall gain cancels in each ratio. Quiet tonal windows unavailable; not perceived static strength.'))


def plot(out,results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names=['pitched-only','baseline-tonal','baseline-full','coupled-tonal','coupled-full','coupled-rebalanced'];labels=['Pitched','Body/no noise','Body/full','Coupled/no noise','Coupled/full','Coupled/rebalanced']
    fig,ax=plt.subplots(2,2,figsize=(13,8),layout='constrained');x=np.arange(len(names))
    for a,key,title in [(ax[0,0],'percentileError','Reference-percentile magnitude error (%)'),(ax[0,1],'shapeError','Full-spectrum shape distance (0–100)')]:
        a.bar(x,[results[n][key] for n in names]);a.set(xticks=x,xticklabels=labels,title=title);a.tick_params(axis='x',rotation=20)
    for a,key,title in [(ax[1,0],'offFraction','Off-harmonic fraction of full-band power (%)'),(ax[1,1],'highHarmonicFraction','H6+ fraction of full-band power (%)')]:
        a.bar(x,[100*results[n]['interior']['predicted'][key] for n in names]);a.axhline(100*results[names[0]]['interior']['reference'][key],color='black',linestyle='--',label='Reference');a.set(xticks=x,xticklabels=labels,title=title);a.tick_params(axis='x',rotation=20);a.legend()
    fig.suptitle('Violin component isolation · frozen performance · spectral labels do not identify noise perceptually')
    fig.savefig(out/'buzz-isolation.png',dpi=150);plt.close(fig)


def audit(out):
    prior.audit(out)
    p=prior.protocol(out,False);f0=np.loadtxt(p['track']['f0']);f0[:,0]=np.rint(f0[:,0]*RATE)
    notes={n['index']:n for n in p['track']['notes']};bounds=[]
    for row in read(out/'evaluation.json')['baseline-full']['notes']:
        n=notes[row['noteId']]
        for w in row['interior'].get('windows',[]):
            a=w['startFrame'];b=w['stopFrame'];track=f0[(f0[:,0]>=a-HOP)&(f0[:,0]<=b+HOP)&(f0[:,0]>=n['start_frame'])&(f0[:,0]<n['start_frame']+n['duration_frames'])]
            if not np.isfinite(track).all() or np.any(track[:,1]<50) or np.any(track[:,1]>2000):raise ValueError('Retained legacy window violates current bounded F0 guard')
            bounds.extend(track[:,1])
    print('Retained windows satisfy finite50–2000Hz guard; observed range',min(bounds) if bounds else None,max(bounds) if bounds else None)


def main(arguments=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True);reg=sub.add_parser('register');reg.add_argument('parent',type=Path);reg.add_argument('out',type=Path)
    for n in ('calibrate','evaluate','audit','run'):sub.add_parser(n).add_argument('out',type=Path)
    a=p.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='calibrate':calibrate(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='audit':audit(a.out)
    else:calibrate(a.out);evaluate(a.out);audit(a.out)
