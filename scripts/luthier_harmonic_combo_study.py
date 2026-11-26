"""Registered harmonic balance x movement listening experiment."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from pyiv import get_injector
from scripts import luthier_crispness_study as prior
from scripts import luthier_source_inference_study as archive
from scripts.bowed_matched_analysis import control_data
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_harmonic_combo import HarmonicComboConfig,HarmonicCombo
from submediant.luthier_harmonic_detail import HarmonicDetailAnalyzer
from submediant.luthier_crispness import CrispnessAnalyzer

def register(parent,out):
    if out.exists():raise ValueError('Use a new output directory')
    archive.verify(parent);p=prior.read(parent/'protocol.json');out.mkdir(parents=True)
    paths=[parent/'complete.json',parent/'protocol.json',Path(p['parent'])/'complete.json',Path(p['prepared'])/'complete.json',Path(p['controls'])/'controls-complete.json']
    save(out/'protocol.json',dict(version='harmonic-combo-v2',parent=str(parent),prepared=p['prepared'],controls=p['controls'],waves=p['parent'],auditions=p['auditions'],
        inputs={str(f):digest(f) for f in paths},code=archive.archive(out),archiveHash=digest(out/'source.zip'),licensing=p['licensing'],limits=p['limits'],
        method='Same-reference amplitude reconstruction diagnostic, no model training or validation claim. Fixed strengths .5,1 for static,motion,both; fullstrength reversed motion negativecontrol; flatbaseline/fullcombo control. No selection. All54 refs and4receivers, same3 auditionnotes.',
        transform='2048 periodic Hann STFT, hop256, zero boundary/padded, inverse overlapadd. Model complex phase retained; reference meanchannelpower only. Shared frozen pitchcurves; prior frozen/realized analysis agreed. H1..min(48,completeNyquistlimit), midpoint cells; loggains linearly interpolated at harmoniccenters, unity DC and outerboundary. Static targets meanpower shares .15..9s. Motion relative frame share ratios, Gaussian sigma1frame log smoothing; motion scalar perharmonic bisected60times to preserve estimated cellpower after +/-24dB clipping, separately for eachstrength. Static andmotion combined then clipped. Smooth .1..15/.9..95s ramps. Insufficient model/reference cell shares1e-10/1e-8 neutral motion; active totalpower>1e-6peak. Gainfloors1e-10. Not missing-harmonic synthesis; model phase/noise amplified.',
        controlsPolicy='Original frozen pitch/amplitude/timing retained. No new pitchtracking/alignment. Fourreceiver global energycompensation perclip, rawenergy/scalar saved. No timevarying envelope restoration; envelope drift reported. Playbackwholeclip RMSmatching separately, reference stereo meanpower; onecommonheadroom perreel. No claimed perceptualloudnessmatch.',
        reliability='Motion logfactor and normalization scalar both multiplied by reliable harmonic/time mask, smoothed mask confidence times exactmask. Entirely unsupported cells unity. Reverse control reverses only each harmonic reliable indices, retaining same support. V1 retained as superseded diagnostic: normalization could alter unreliable cells.',
        metrics='Frozen referencepercentiles/fullPSD plus 2048 sustained harmonic shares/motion, raw andcompensated energy, envelope drift. Same-reference gains are oracle information, lower errors do not establish generalization. All roles retained; tracked/fallback separate.',budget=54*10*4))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def audit(out,live=False):
    p=prior.read(out/'protocol.json')
    if digest(out/'protocol.json')!=prior.read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Protocol/archive changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h:raise ValueError('Changed input: '+f)
    for key in ('parent','prepared','waves'):archive.verify(Path(p[key]))
    control_data(Path(p['controls']))
    if live:
        for f,h in p['code'].items():
            if digest(Path(f))!=h:raise ValueError('Changed implementation')
    return p

def run(out):
    p=audit(out,True);inj=get_injector(HarmonicComboConfig());combo=inj.inject(HarmonicCombo);detail=inj.inject(HarmonicDetailAnalyzer);crisp=inj.inject(CrispnessAnalyzer);a=crisp.spectra
    prep=Path(p['prepared']);records=prior.read(prep/'prepared/records.json')['records'];controls=control_data(Path(p['controls']));gains=prior.read(prep/'frozen.json')['selections']
    folder=out/'waves';folder.mkdir();reels={(s,strength):[] for s in prior.SOURCES for strength in (.5,1.)};rows=[];factors=[];count=0
    for r in records:
        with np.load(prep/f"prepared/pair-{r['index']:03d}.npz") as data:
            for si,s in enumerate(prior.SOURCES):
                ref=data['reference_'+s];gain=gains[s]['gain']
                with np.load(Path(p['waves'])/f"waves/{r['index']:03d}-{s}.npz") as previous:base=previous['baseline'];flat=previous['flat-baseline']
                bends=controls[r['rows'][si]['key']]['observation']['notes'][0]['bends'];pitch=440*2**((r['pitch']-69+np.interp(np.arange(24000),[b['offset_frames'] for b in bends],[b['semitones'] for b in bends]))/12)
                state=combo.prepare(ref,base,pitch);waves={'baseline':base,'flat-baseline':flat};meta={}
                for strength in (.5,1.):
                    for kind in ('static','motion','both'):
                        name=f'{kind}-{strength:g}';waves[name],meta[name]=combo.transform(state,base,kind,strength)
                waves['reversed'],meta['reversed']=combo.transform(state,base,'reversed',1.)
                waves['flat-both'],meta['flat-both']=combo.transform(combo.prepare(ref,flat,pitch),flat,'both',1.)
                repeat,_=combo.transform(state,base,'both',1.);np.testing.assert_array_equal(repeat,waves['both-1'])
                summaries={};f0=pitch[detail.centers()];harmonics=min(24,int(12000/f0.max()-.5));valid=np.ones(len(f0),bool)
                refdetail=detail.summarize(detail.partition(detail.powers(ref,2048),f0,harmonics),valid);refpower=a.power(ref)
                for name,y in waves.items():
                    power=np.mean([a.power(v*gain) for v in y],axis=0)
                    summaries[name]=dict(spectral=a.report(refpower,power,name),harmonic=[detail.summarize(detail.partition(detail.powers(v,2048),f0,harmonics),valid) for v in y],intervention=meta.get(name))
                    count+=4
                baseline_shares=np.mean([v['meanShares'] for v in summaries['baseline']['harmonic']],axis=0)
                for name,value in summaries.items():
                    shares=np.mean([v['meanShares'] for v in value['harmonic']],axis=0)
                    value['realizedBalanceDeltaShares']=(shares-baseline_shares).tolist()
                    value['realizedBalanceTotalVariation']=float(.5*np.sum(abs(shares-baseline_shares)))
                rows.append(dict(pair=r['index'],source=s,pitch=r['pitch'],role=r['role'],tracking=r['pitchStatuses'][si],referenceHarmonic=refdetail,arms=summaries))
                np.savez_compressed(folder/f"{r['index']:03d}-{s}.npz",**waves)
                if r['index'] in p['auditions']:
                    target=np.sqrt(np.mean((base[0]*gain)**2));rr=np.repeat(ref,2,axis=1) if ref.shape[1]==1 else ref
                    for strength in (.5,1.):
                        clips=[('reference',rr)]+[(name,np.repeat((waves[name][0]*gain)[:,None],2,axis=1)) for name in ('baseline',f'static-{strength:g}',f'motion-{strength:g}',f'both-{strength:g}')]
                        for name,x in clips:
                            level=float(target/max(np.sqrt(np.mean(x*x)),1e-30));reels[s,strength].extend([x*level,np.zeros((4800,2))]);factors.append(dict(pair=r['index'],source=s,strength=strength,arm=name,playbackGain=level))
                        reels[s,strength].append(np.zeros((12000,2)))
                print('Processed',r['index'],s,flush=True)
    if count>p['budget']:raise ValueError('Budget exceeded')
    save(out/'diagnostics.json',rows);save(out/'playback-factors.json',factors);save(out/'render-proof.json',dict(receiverWaves=count,exactReplay=True))
    for (s,strength),clips in reels.items():
        x=np.concatenate(clips);headroom=min(1.,.9/max(abs(x).max(),1e-30));sf.write(out/f'{s}-{strength:g}.wav',x*headroom,24000,subtype='PCM_16');save(out/f'{s}-{strength:g}-headroom.json',dict(gain=headroom))
    report(out);audit(out);archive.finish(out)

def report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=prior.read(out/'protocol.json');rows=prior.read(out/'diagnostics.json');summary=[]
    fig,axes=plt.subplots(2,1,figsize=(12,8),layout='constrained')
    names=('baseline','static-1','motion-1','both-1')
    for si,s in enumerate(prior.SOURCES):
        row=next(r for r in rows if r['source']==s and r['pair']==p['auditions'][0]);percentile=row['arms']['baseline']['spectral']['percentiles'];n=percentile['schema']['effectiveBands'];x=np.arange(n)
        axes[si].plot(x,100*np.array(percentile['reference']['shares']),'o-',label='reference')
        for name in names:axes[si].plot(x,100*np.array(row['arms'][name]['spectral']['percentiles']['predicted']['shares']),'o-',label=name)
        edges=percentile['schema']['frequencyEdgesHz'];axes[si].set_xticks(x,[f'{l:.0f}–{h:.0f}' for l,h in zip(edges[:-1],edges[1:])],rotation=35,ha='right');axes[si].set(title=s+': first predeclared note',xlabel='Reference-energy percentile band (Hz)',ylabel='Full-spectrum share (%)');axes[si].legend()
        for status in ('tracked','fallback'):
            rr=[r for r in rows if r['source']==s and r['tracking']==status]
            for name in row['arms']:
                summary.append(dict(source=s,tracking=status,arm=name,notes=len(rr),fineShapeMedian=float(np.median([r['arms'][name]['spectral']['fineShapePercent'] for r in rr])),
                    motionMedian=float(np.median([np.mean([v['motionMedian'] for v in r['arms'][name]['harmonic']]) for r in rr])),referenceMotionMedian=float(np.median([r['referenceHarmonic']['motionMedian'] for r in rr])),
                    envelopeDriftDbMedian=float(np.median([r['arms'][name]['intervention']['envelopeDriftDbRms'] for r in rr])) if name not in ('baseline','flat-baseline') else 0.))
    fig.savefig(out/'percentiles.png',dpi=140);plt.close(fig);save(out/'summary.json',summary)
    body='<!doctype html><meta charset="utf-8"><title>Luthier harmonic combination</title><style>body{font:17px system-ui;max-width:1100px;margin:30px auto;padding:20px;line-height:1.6}audio,img{width:100%}</style><h1>Targeted harmonics plus sustained movement</h1><p>Every note: <b>reference → baseline → harmonic balance only → harmonic movement only → both</b>. The same three predeclared notes repeat this order. All clips are RMS-matched for playback, followed by common headroom. Start with the full-strength combination, then compare half strength.</p>'
    for s in prior.SOURCES:
        body+=f'<h2>{s}</h2><p>Full strength</p><audio controls src="{s}-1.wav"></audio><p>Half strength</p><audio controls src="{s}-0.5.wav"></audio>'
        rr=[r for r in summary if r['source']==s and r['tracking']=='tracked' and r['arm'] in names]
        body+='<p>Tracked subset median full-spectrum shape distances (same-reference reconstruction): '+', '.join(f'{r["arm"]} {r["fineShapeMedian"]:.2f}' for r in rr)+'.</p>'
    body+='<img src="percentiles.png"><p>This is a reference-conditioned listening diagnostic: the recording supplies amplitude targets, but no recorded audio or phase is mixed into the model. Lower error here is not independent validation. Gains are bounded to ±24 dB and cannot manufacture a missing partial. The model’s own weak residual/noise can be amplified. Whole-clip energy is preserved, but spectral changes can change the volume envelope; JSON reports that drift. Model phase, existing pitch/amplitude controls, body and timing remain frozen.</p><p>Motion is normalized to preserve estimated mean cell energy before frequency interpolation; realized balance may drift. 85 ms windows blur fast detail. Unmeasured geometry, recording-chain effects, licensing limits and body accuracy above 3.6 kHz remain unresolved. No candidate is promoted.</p><p><a href="summary.json">Summary</a> · <a href="diagnostics.json">All percentile, harmonic and envelope results</a> · <a href="protocol.json">Protocol</a></p>'
    (out/'report.html').write_text(body)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True);r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for n in ('run','audit'):sub.add_parser(n).add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.command=='register':register(args.parent.resolve(),args.output.resolve())
    elif args.command=='run':run(args.output.resolve())
    else:audit(args.output.resolve());archive.verify(args.output.resolve());print('Audit passed')

if __name__=='__main__':main()
