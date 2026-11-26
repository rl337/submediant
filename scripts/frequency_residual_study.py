"""Paired filtering, frequency-localized discrepancy and spectral-difference audio."""
import argparse
from dataclasses import asdict
from pathlib import Path
from hashlib import sha256
import json
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_pulse_audition import PulseStudyConfig
from scripts.bowed_pulse_grid import audit as audit_grid,verify as verify_grid,native
from scripts.bowed_texture_study import context
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.frequency_residual import FrequencyResidualOptions,FrequencyResidualAnalyzer
from submediant.bowed_pulse import PulseBowedModel
from submediant.instrument_description import canonical_json
ROOT=Path(__file__).resolve().parents[1]
CUTOFFS=(100,160,250,400,630,1000,1600,1900,2500,3400,4000,6300,8000,10000)
BANDS=((100,400),(400,1000),(1000,1900),(1900,3400),(3400,6300),(6300,10000))
class FrequencyResidualConfig(PulseStudyConfig):
    def get_frequency_residual_options(self):return FrequencyResidualOptions()
    def get_frequency_residual_analyzer_class(self):return FrequencyResidualAnalyzer
    def configure(self):
        super().configure();self.register_instance(FrequencyResidualOptions,self.get_frequency_residual_options())
        self.register(FrequencyResidualAnalyzer,self.get_frequency_residual_analyzer_class(),singleton=True)
def read(path):return json.loads(path.read_text())

def run(parent,out):
    import soundfile as sf
    if out.exists():raise ValueError('Preserve previous diagnostic; use new directory')
    audit_grid(parent);_,corpus=verify_grid(parent,False);frozen=read(parent/'frozen.json');out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    inj=get_injector(FrequencyResidualConfig());analyzer=inj.inject(FrequencyResidualAnalyzer)
    p=dict(parent=str(parent),inputs={str(parent/n):digest(parent/n) for n in ('protocol.json','frozen.json','complete.json')},source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        options=asdict(analyzer.options),analyzer_id=analyzer.implementation_id,cutoffs=CUTOFFS,bands=BANDS,
        scope='Report-only paired filtering of fixed original and selected pulse models; no fitting or promotion. Previously examined target-conditioned performances.',
        metrics='Squared STFT magnitude discrepancy with one-sided FFT weights. Report reference and original discrepancy retained; normalized RMSE% uses remaining reference energy and can exceed100%. Not previous compound texture loss.',
        weights='Whole phrase: equal frame weights normalized once to total reference spectral energy. Note-contained: equal original-reference energy per eligible note; fixed across masks/models.',
        listening='Reference then model with identical masks/sweep; common headroom, no per-arm or per-band normalization. Residuals use positive magnitude difference and source phase; they are overlap-add approximations, not isolated physical error.',
        limits=['Magnitude metrics ignore phase but remain sensitive to pitch, timing, expression and recording differences.','STFT filtering is an offline analysis transform, not a causal physical body filter.',
                'Moving-cutoff auditions and fixed-cutoff aggregate metrics are distinct.','Full-phrase STFT uses zero padding at excerpt edges; reference and model share excerpt length. No claims about unobserved tails beyond excerpt.',
                'Missing/excess sonification cannot be added to the model to reconstruct the recording.','A ratio is withheld below1% reference energy retained; absolute/excess discrepancy remains visible.'])
    save(out/'protocol.json',p);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    reports=[]
    try:
        for track in corpus['tracks']:
            family=track['family'];folder=out/family;folder.mkdir();ctx=context(track,inj);a,b=track['start_frame'],track['stop_frame']
            reference,rate=sf.read(track['reference']);assert rate==24000
            selected=PulseBowedModel.parse(canonical_json(frozen[family]['model']));_,raw=native(dict(ctx,gain=1.),selected.pulse,inj)
            pinned,rate=sf.read(parent/family/'selected-raw.wav');assert rate==24000;np.testing.assert_array_equal(raw.astype(np.float32),pinned.astype(np.float32))
            waves={'original':ctx['tagged'][a:b],'selected':raw[a:b]*ctx['gain']};length=len(reference);assert all(len(x)==length for x in waves.values())
            r=analyzer.transform(reference);models={name:analyzer.transform(x) for name,x in waves.items()}
            for x,z in [(reference,r),*[(waves[n],z) for n,z in models.items()]]:np.testing.assert_allclose(x,analyzer.restore(z,length),rtol=0,atol=2e-14)
            notes=[dict(n,start_frame=n['start_frame']-a) for n in track['notes']]
            note_weights,support=analyzer.weights(r,notes,length);weight_sets={'whole_phrase':analyzer.whole_weights(r),'note_contained':note_weights}
            results={};masks={'unfiltered':np.ones(len(analyzer.freq))}
            for cutoff in CUTOFFS:
                lp,hp=analyzer.cutoff(cutoff);masks[f'lowpass-{cutoff}']=lp;masks[f'highpass-{cutoff}']=hp
            for low,high in BANDS:
                band,removed=analyzer.bandpass(low,high);masks[f'band-{low}-{high}']=band;masks[f'remove-{low}-{high}']=removed
            for name,m in models.items():
                results[name]={}
                for scope,weights in weight_sets.items():
                    rows={label:analyzer.score(r,m,mask,weights) for label,mask in masks.items()};base=rows['unfiltered']
                    for cutoff in CUTOFFS:
                        lo,hi=rows[f'lowpass-{cutoff}'],rows[f'highpass-{cutoff}']
                        assert abs(lo['squared_error']+hi['squared_error']-base['squared_error'])<1e-12
                        assert abs(lo['reference_retained_fraction']+hi['reference_retained_fraction']-1)<1e-12
                    for low,high in BANDS:
                        kept,removed=rows[f'band-{low}-{high}'],rows[f'remove-{low}-{high}']
                        assert abs(kept['squared_error']+removed['squared_error']-base['squared_error'])<1e-12
                        assert abs(kept['reference_retained_fraction']+removed['reference_retained_fraction']-1)<1e-12
                    results[name][scope]=rows
            audio={'reference':reference,**waves};selected_z=models['selected']
            band,removed=analyzer.bandpass(1900,3400)
            for label,mask in (('body-band',band),('without-body-band',removed)):
                for name,z in [('reference',r),*models.items()]:audio[f'{label}-{name}']=analyzer.restore(z*mask[:,None],length)
            cuts=np.geomspace(10000,100,r.shape[1]);lp,hp=analyzer.cutoff(cuts)
            for label,mask in (('lowpass-sweep',lp),('highpass-sweep',hp)):
                for name,z in (('reference',r),('selected',selected_z)):audio[f'{label}-{name}']=analyzer.restore(z*mask,length)
            for name,z in models.items():
                missing,excess=analyzer.residuals(r,z)
                audio[f'{name}-missing']=analyzer.restore(missing,length);audio[f'{name}-excess']=analyzer.restore(excess,length)
                sf.write(folder/(name+'-missing-raw.wav'),audio[f'{name}-missing'],24000,subtype='FLOAT')
                sf.write(folder/(name+'-excess-raw.wav'),audio[f'{name}-excess'],24000,subtype='FLOAT')
            peak=max(float(np.max(abs(x))) for x in audio.values());headroom=min(1.,.9/peak)
            for name,x in audio.items():
                assert np.isfinite(x).all();sf.write(folder/(name+'.wav'),x*headroom,24000,subtype='PCM_24')
            orders={'body-band':['body-band-reference','body-band-original','body-band-selected'],
                    'without-body-band':['without-body-band-reference','without-body-band-original','without-body-band-selected'],
                    'lowpass-sweep':['lowpass-sweep-reference','lowpass-sweep-selected'],
                    'highpass-sweep':['highpass-sweep-reference','highpass-sweep-selected'],
                    'residual':['selected-missing','selected-excess']}
            for name,order in orders.items():sf.write(folder/(name+'-comparison.wav'),np.concatenate([part for key in order for part in (audio[key]*headroom,np.zeros(12000))]),24000,subtype='PCM_24')
            # Optional clearly labeled common4x audition; unboosted files remain primary.
            residual_peak=max(float(np.max(abs(audio['selected-'+name]))) for name in ('missing','excess'))
            boost=min(4.,.9/max(residual_peak,1e-15))
            sf.write(folder/'residual-boosted-comparison.wav',np.concatenate([part for name in ('missing','excess') for part in (audio['selected-'+name]*boost,np.zeros(12000))]),24000,subtype='PCM_24')
            report=dict(family=family,phrase_seconds=length/24000,note_support=support,results=results,common_headroom=headroom,raw_peak=peak,
                residual_boost=boost,orders=orders,model_gain=ctx['gain'],sweep=dict(direction='10000Hz to100Hz',cutoff_first=float(cuts[0]),cutoff_last=float(cuts[-1]),transition_octaves=analyzer.options.transition_octaves))
            save(folder/'report.json',report);reports.append(report)
            plot(folder,report,analyzer,r,selected_z)
            print(family,{n:round(v['whole_phrase']['unfiltered']['normalized_error_percent'],3) for n,v in results.items()},flush=True)
        save(out/'report.json',dict(tracks=reports,limits=p['limits']))
        for name,h in p['source_sha256'].items():
            if digest(ROOT/name)!=h:raise ValueError('Source changed')
        audit_grid(parent);save(out/'complete.json',{str(x.relative_to(out)):digest(x) for x in sorted(out.rglob('*')) if x.is_file()})
    except BaseException as e:
        save(out/'failed.json',dict(error=str(e)));raise

def plot(folder,report,analyzer,r,m):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    for col,kind in enumerate(('lowpass','highpass')):
        for name,color in (('original','#356c9b'),('selected','#b76b31')):
            rows=[report['results'][name]['whole_phrase'][f'{kind}-{c}'] for c in CUTOFFS]
            axes[0,col].plot(CUTOFFS,[x['normalized_error_percent'] if x['normalized_error_percent'] is not None else np.nan for x in rows],'o-',label=name,color=color)
            axes[1,col].plot(CUTOFFS,[100*x['error_retained_fraction'] for x in rows],'o-',label=name+' discrepancy',color=color)
        rows=[report['results']['selected']['whole_phrase'][f'{kind}-{c}'] for c in CUTOFFS]
        axes[1,col].plot(CUTOFFS,[100*x['reference_retained_fraction'] for x in rows],'--',label='reference energy',color='#555555')
        axes[0,col].set_title(kind+' retained-signal error');axes[1,col].set_title(kind+' retained energy / discrepancy')
    for ax in axes.flat:ax.set_xscale('log');ax.set_xlabel('Cutoff Hz');ax.grid(alpha=.2);ax.legend(fontsize=8)
    for ax in axes[0]:ax.set_ylabel('Normalized magnitude RMSE (%)')
    for ax in axes[1]:ax.set_ylabel('Percent of unfiltered total')
    fig.suptitle(report['family'].title()+' — identical filtering, fixed levels, full phrase\nMagnitude discrepancy, not the previous compound fitting score. Ratios hidden below1% retained reference energy.')
    fig.tight_layout();fig.savefig(folder/'frequency-sweep.png',dpi=170);plt.close(fig)
    ar,am=abs(r),abs(m);delta=ar-am;norm=max(float(np.max(ar)),1e-15)
    fig,axes=plt.subplots(2,1,figsize=(12,7),sharex=True)
    seconds=np.arange(r.shape[1])*analyzer.options.hop_frames/24000
    for ax,value,title in ((axes[0],np.maximum(delta,0),'Reference-dominant magnitude (missing relative to model)'),(axes[1],np.maximum(-delta,0),'Model-dominant magnitude (excess relative to reference)')):
        db=20*np.log10(np.maximum(value/norm,1e-4));mesh=ax.pcolormesh(seconds,analyzer.freq,db,shading='auto',vmin=-60,vmax=0,cmap='magma')
        ax.set_ylim(80,8000);ax.set_yscale('log');ax.set_ylabel('Hz');ax.set_title(title);fig.colorbar(mesh,ax=ax,label='dB relative to peak reference bin')
    axes[1].set_xlabel('Seconds into excerpt');fig.suptitle('Spectral differences include timing/pitch/recording effects; not isolated physical components')
    fig.tight_layout();fig.savefig(folder/'spectral-difference.png',dpi=170);plt.close(fig)

def audit(out):
    p=read(out/'protocol.json');assert digest(out/'protocol.json')==read(out/'registered.json')['protocol_sha256']
    audit_grid(Path(p['parent']))
    for name,h in p['inputs'].items():
        if digest(Path(name))!=h:raise ValueError('Input changed')
    for name,h in read(out/'complete.json').items():
        if digest(out/name)!=h:raise ValueError('Artifact changed')
    print('Paired-filter diagnostics, inputs and spectral-difference auditions verified.')
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('run');a.add_argument('parent',type=Path);a.add_argument('output',type=Path)
    a=sub.add_parser('audit');a.add_argument('output',type=Path);args=p.parse_args(argv)
    if args.action=='run':run(args.parent,args.output)
    else:audit(args.output)
if __name__=='__main__':main()
