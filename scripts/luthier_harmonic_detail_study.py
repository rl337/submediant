"""Diagnose sustained harmonic structure in sealed performance-matched clips."""
import argparse
import os
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import luthier_crispness_study as parent
from scripts import luthier_source_inference_study as archive
from scripts.bowed_reference_movement import MovementConfig,ReferenceMovementTracker
from scripts.bowed_matched_analysis import control_data
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_harmonic_detail import HarmonicDetailAnalyzer,HarmonicDetailConfig

ARMS=('baseline','shelf-challenger','attack-challenger','both-challengers','original','flat-baseline')

def register(study,out):
    if out.exists():raise ValueError('Preserve previous output; use a new directory')
    p=parent.protocol(study,False);archive.verify(study)
    prepared=Path(parent.read(Path(p['parent'])/'protocol.json')['parent'])
    controls=Path(parent.read(prepared/'protocol.json')['controls'])
    out.mkdir(parents=True)
    save(out/'protocol.json',dict(version='harmonic-detail-v1',parent=str(study.resolve()),prepared=str(prepared),controls=str(controls),
        inputs={str(f.resolve()):digest(f) for f in (study/'complete.json',study/'protocol.json',prepared/'complete.json',controls/'controls-complete.json')},
        code=archive.archive(out),archiveHash=digest(out/'source.zip'),arms=ARMS,auditions=p['auditions'],licensing=p['licensing'],
        method='Report only, no fitting, selection, rendering or promotion. All 54 references, all roles separately; previously examined data. Frozen performance curves unchanged. 2048 and4096 symmetric Hann, demean, one-sided Parseval, stereo channel-power mean, hop256, common centers6848..19072. Complete windows only. 24k sample rate. Finite windows limit temporal resolution to85/171ms; hop is not resolution.',
        pitch='Two views: frozen synthesized bend curve shared across reference/models; independently realized pitch via existing +/-100cent anchored normalized-autocorrelation tracker with correlation>=.8. Strongest whole-clip reference channel used for tracking, never waveform downmix. Interpolate only accepted brackets <=20ms apart. Common valid frames across every arm and receiver; no silent pitch substitution. Frozen tracked/fallback strata retained; tracked primary. No pitch changes to audio.',
        partitions='H1..min(24,floor(12000/max-valid-f0-.5)) complete midpoint cells plus full-domain residual. Same count within note across modes and receivers. Fractional FFT-bin overlap. Narrow cores halfwidth min(.45f0,max(23.4375Hz,.08f0)), fixed Hz floor across resolutions. Core concentration not identified noise. Above3500Hz share cross-check. Upper share above4.5f0; upper-only motion H5..Hcount requires >=0.1% total power.',
        motion='Adjacent Hellinger distance between per-window normalized cell powers; median/p90 within recording, not framewise matching. Same full-domain normalization removes scalar AM but not within-window AM/vibrato leakage. Aggregate receiver values within note, then paired medians across notes; overlapping windows and receivers are not replications.',
        limits=p['limits']+['No causal or perceptual identification. Missing pitch frames unavailable; narrow masks sensitive to leakage/vibrato. Body above3600Hz not numerically validated. 0.285..0.795s centers assumed sustain, not annotated bow events. No new audio synthesized.'],
        budget='54 references x6arms x4receivers x2windows x2pitchviews; stop after fixed inventory'))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def tracked_path(tracker,x,anchor,centers):
    if x.ndim==2:x=x[:,int(np.argmax(np.mean(x*x,axis=0)))]
    track,meta=tracker.track(x,anchor);t=track[:,0];f=track[:,1];result=[]
    for c in centers/24000:
        j=int(np.searchsorted(t,c));j=max(1,min(j,len(t)-1))
        result.append(float(np.interp(c,t[j-1:j+1],f[j-1:j+1])) if f[j-1]>0 and f[j]>0 and t[j]-t[j-1]<=.020001 else np.nan)
    return np.array(result),dict(accepted=meta['accepted'],total=meta['total'],searchCents=meta['search_cents'],minimumCorrelation=meta['minimum_correlation'],pathHz=[None if not np.isfinite(v) else float(v) for v in result])

def run(out):
    p=parent.read(out/'protocol.json')
    if digest(out/'protocol.json')!=parent.read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h:raise ValueError('Input changed: '+f)
    for f,h in p['code'].items():
        if digest(Path(f))!=h:raise ValueError('Code changed: '+f)
    study=Path(p['parent']);archive.verify(study);prepared=Path(p['prepared']);archive.verify(prepared);controls=control_data(Path(p['controls']))
    a=get_injector(HarmonicDetailConfig()).inject(HarmonicDetailAnalyzer);tracker=get_injector(MovementConfig()).inject(ReferenceMovementTracker)
    records=parent.read(prepared/'prepared/records.json')['records'];details=[];pitch=[]
    for r in records:
        with np.load(prepared/f"prepared/pair-{r['index']:03d}.npz") as data:
            for si,s in enumerate(parent.SOURCES):
                ref=data['reference_'+s]
                with np.load(study/f"waves/{r['index']:03d}-{s}.npz") as wave:clips={'reference':[ref],**{arm:list(wave[arm]) for arm in ARMS}}
                bends=controls[r['rows'][si]['key']]['observation']['notes'][0]['bends'];nominal=440*2**((r['pitch']-69)/12)
                frozen=nominal*2**(np.interp(a.centers(),[b['offset_frames'] for b in bends],[b['semitones'] for b in bends])/12)
                paths={};metadata={}
                for name,xx in clips.items():
                    pairs=[tracked_path(tracker,x,r['evidence']['anchors'][si],a.centers()) for x in xx]
                    paths[name]=[v[0] for v in pairs];metadata[name]=[v[1] for v in pairs]
                finite=np.concatenate([v[np.isfinite(v)] for values in paths.values() for v in values]+[frozen]);count=min(24,int(np.floor(12000/finite.max()-.5)))
                common=np.logical_and.reduce([np.isfinite(v) for values in paths.values() for v in values])
                pitch.append(dict(pair=r['index'],source=s,frozenHz=frozen.tolist(),status=r['pitchStatuses'][si],commonFrames=int(common.sum()),paths=metadata))
                for window in (2048,4096):
                    powers={name:[a.powers(x,window) for x in xx] for name,xx in clips.items()}
                    energy_valid=np.logical_and.reduce([v.sum(axis=1)>1e-12 for pp in powers.values() for v in pp])
                    for mode in ('frozen','realized'):
                        valid=energy_valid & (common if mode=='realized' else True)
                        measurements={name:[a.summarize(a.partition(pp,frozen if mode=='frozen' else paths[name][i],count),valid) for i,pp in enumerate(values)] for name,values in powers.items()}
                        details.append(dict(pair=r['index'],source=s,pitch=r['pitch'],string=r['string'],role=r['role'],tracking=r['pitchStatuses'][si],window=window,mode=mode,harmonics=count,arms=measurements))
                print('Measured',r['index'],s,'realized common frames',int(common.sum()),flush=True)
    save(out/'details.json',details);save(out/'pitch.json',pitch)
    metrics=('upperShare','high3500Share','upperHarmonicShare','coreConcentration','motionMedian','motionP90','upperMotionMedian')
    summaries=[]
    for s in parent.SOURCES:
        for window in (2048,4096):
            for mode in ('frozen','realized'):
                for status in ('tracked','fallback'):
                    for role in ('train','development','evaluation','all-examined'):
                        rows=[d for d in details if d['source']==s and d['window']==window and d['mode']==mode and d['tracking']==status and (role=='all-examined' or d['role']==role)]
                        for arm in ARMS:
                            result={}
                            for metric in metrics:
                                pairs=[]
                                for d in rows:
                                    rr=d['arms']['reference'][0];mm=d['arms'][arm]
                                    if rr['available'] and rr.get(metric) is not None and all(m['available'] and m.get(metric) is not None for m in mm):pairs.append((rr[metric],float(np.mean([m[metric] for m in mm]))))
                                if pairs:
                                    z=np.array(pairs);delta=z[:,1]-z[:,0]
                                    result[metric]=dict(notes=len(z),referenceMedian=float(np.median(z[:,0])),modelMedian=float(np.median(z[:,1])),pairedDeltaMedian=float(np.median(delta)),modelLower=int(np.sum(delta<0)),deltaQuartiles=np.quantile(delta,[.25,.75]).tolist())
                            summaries.append(dict(source=s,window=window,mode=mode,tracking=status,role=role,arm=arm,metrics=result))
    save(out/'summary.json',summaries);calibrate(out,a);report(out);archive.finish(out)

def calibrate(out,a):
    t=np.arange(24000)/24000;f=220.;phase=2*np.pi*f*t
    vibrato=f*2**((35*np.sin(2*np.pi*5*t))/1200);vp=2*np.pi*np.cumsum(vibrato)/24000
    stack=lambda ph:sum(np.sin(h*ph)/h for h in range(1,13))
    cases={'stationary':(stack(phase),np.full(24000,f)),
        'slow-am':(stack(phase)*(1+.4*np.sin(2*np.pi*5*t)),np.full(24000,f)),
        'vibrato':(stack(vp),vibrato),
        'harmonic-motion':(np.sin(phase)+(.5+.45*np.sin(2*np.pi*8*t))*np.sin(6*phase),np.full(24000,f)),
        'detuned35cents':(stack(phase*2**(35/1200)),np.full(24000,f*2**(35/1200)))}
    rows=[]
    for name,(x,trajectory) in cases.items():
        for window in (2048,4096):
            for mode in ('actual','fixed220'):
                path=trajectory[a.centers()] if mode=='actual' else np.full(len(a.centers()),f)
                rows.append(dict(case=name,window=window,pitchMode=mode,metrics=a.summarize(a.partition(a.powers(x,window),path,24),np.ones(len(path),bool))))
    save(out/'synthetic-controls.json',rows)

def report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=parent.read(out/'protocol.json');rows=parent.read(out/'summary.json');details=parent.read(out/'details.json')
    fig,axes=plt.subplots(2,3,figsize=(15,8),layout='constrained')
    for si,s in enumerate(parent.SOURCES):
        for j,(metric,title) in enumerate((('upperShare','Energy above 4.5 × pitch'),('coreConcentration','Harmonic core concentration'),('motionMedian','Sustained spectral motion'))):
            ax=axes[si,j]
            for k,window in enumerate((2048,4096)):
                rr=[r for r in rows if r['source']==s and r['window']==window and r['mode']=='realized' and r['tracking']=='tracked' and r['role']=='all-examined' and r['arm'] in ARMS[:4]]
                labels=['reference',*ARMS[:4]];values=[rr[0]['metrics'][metric]['referenceMedian'],*[r['metrics'][metric]['modelMedian'] for r in rr]] if rr and metric in rr[0]['metrics'] else []
                if values:ax.plot(range(5),100*np.array(values),'o-',label=f'{window} frames')
            ax.set_xticks(range(5),['reference','baseline','shelf','attack','both'],rotation=30);ax.set_title(s+': '+title);ax.set_ylabel('Percent' if j<2 else 'Median Hellinger distance ×100');ax.legend()
    fig.savefig(out/'detail.png',dpi=140);plt.close(fig)
    fig,axes=plt.subplots(2,1,figsize=(12,7),layout='constrained')
    for si,s in enumerate(parent.SOURCES):
        row=next(d for d in details if d['source']==s and d['pair']==p['auditions'][0] and d['window']==2048 and d['mode']=='frozen')
        for name in ('reference','baseline','both-challengers'):
            profile=np.mean([r['meanShares'] for r in row['arms'][name]],axis=0)
            axes[si].plot(range(1,len(profile)),100*profile[:-1],'o-',label=name)
        axes[si].set(title=s+': first predeclared audition note, frozen pitch cells',xlabel='Harmonic number',ylabel='Full-spectrum energy share (%)');axes[si].legend()
    fig.savefig(out/'harmonics.png',dpi=140);plt.close(fig)
    link=os.path.relpath(Path(p['parent']),out)
    body='<!doctype html><meta charset="utf-8"><title>Luthier sustained harmonic detail</title><style>body{font:16px system-ui;max-width:1200px;margin:30px auto;padding:20px;line-height:1.5}img{width:100%}</style><h1>Where does the missing crispness live?</h1>'
    body+=f'<p><a href="{link}/report.html">Reference-percentile diagnostics and original three-note factorial audio</a> remain the full-spectrum starting point. This sidecar examines harmonic placement and sustained motion without fitting or changing the instruments.</p>'
    body+='<p>Summary plots use the inherited pitch-tracked subset, independently measured acoustic pitch and common valid frames. Receivers are averaged within each note; notes supply paired comparisons. All examined roles are pooled only for these descriptive plots. JSON separates roles, tracked/fallback cases and frozen/realized pitch sensitivity.</p><img src="detail.png"><img src="harmonics.png">'
    body+='<p>Motion means changes in relative harmonic-cell energy, not volume or pitch movement. Windows span 85/171 ms; the 10.7 ms hop does not resolve 10.7 ms events. Narrow-core spread can come from vibrato, leakage or recording noise; it is not an identified bow mechanism. Above 3600 Hz remains outside demonstrated body-model accuracy. No arm is declared perceptually optimal.</p><p><a href="summary.json">Paired summaries</a> · <a href="details.json">Every note and receiver</a> · <a href="pitch.json">Pitch availability and paths</a> · <a href="synthetic-controls.json">Stationary, AM, vibrato, harmonic-motion and tuning controls</a> · <a href="protocol.json">Registered protocol and limitations</a></p>'
    (out/'report.html').write_text(body)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    for name in ('run','audit'):sub.add_parser(name).add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.command=='register':register(args.study.resolve(),args.output.resolve())
    elif args.command=='run':run(args.output.resolve())
    else:
        out=args.output.resolve();archive.verify(out);p=parent.read(out/'protocol.json')
        if digest(out/'protocol.json')!=parent.read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Registration/archive changed')
        for f,h in p['inputs'].items():
            if digest(Path(f))!=h:raise ValueError('Input changed')
        archive.verify(Path(p['parent']));archive.verify(Path(p['prepared']));control_data(Path(p['controls']))
        print('Audit passed')

if __name__=='__main__':main()
