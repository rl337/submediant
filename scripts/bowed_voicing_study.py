"""Report-only violin harmonic and absolute-frequency/body comparison."""
import argparse
from pathlib import Path
import json
from hashlib import sha256
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_pulse_audition import PulseStudyConfig
from scripts.bowed_texture_study import audit,protocol,context
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.bowed_voicing import VoicingOptions,BowedVoicingAnalyzer
from submediant.bowed_dsp import BowedInstrumentFactory,excitation_spans,bowed_frequencies
from submediant.bowed_physics import definition
from submediant.audio_component import AudioBlock

class VoicingConfig(PulseStudyConfig):
    def get_voicing_analyzer_class(self):return BowedVoicingAnalyzer
    def configure(self):
        super().configure();self.register_instance(VoicingOptions,VoicingOptions());self.register(BowedVoicingAnalyzer,self.get_voicing_analyzer_class(),singleton=True)

def study(parent,out):
    import soundfile as sf
    if out.exists():raise ValueError('Use new diagnostic directory')
    audit(parent);p=protocol(parent,False);t=next(t for t in p['tracks'] if t['family']=='violin')
    out.mkdir(parents=True);source=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,d in source.items():z.writestr(n,d)
    save(out/'protocol.json',dict(parent=str(parent),parent_complete_sha256=digest(parent/'complete.json'),source_sha256={n:sha256(d).hexdigest() for n,d in source.items()},
        source_zip_sha256=digest(out/'source.zip'),window_frames=4096,hop_frames=1024,margin_frames=1200,
        scope='Whole-phrase sustained-interior diagnostic, not second-voice identification or body inversion. All exposed notes, not a held-out fit.'))
    inj=get_injector(VoicingConfig());analyzer=inj.inject(BowedVoicingAnalyzer);ctx=context(t,inj);d=definition(ctx['seed'])
    native=inj.inject(BowedInstrumentFactory).create(d).process(ctx['resolved'],{},ctx['frames']).outputs
    np.testing.assert_array_equal(native['out']*ctx['gain'],ctx['tagged'])
    reference,rate=sf.read(t['reference']);assert rate==24000
    ref=np.zeros(ctx['frames']);ref[t['start_frame']:t['stop_frame']]=reference
    f0=np.loadtxt(t['f0']);f0[:,0]=np.rint(f0[:,0]*24000)
    edges=np.geomspace(80,8000,17);freq=analyzer.freq;band_masks=[(freq>=a)&(freq<b) for a,b in zip(edges[:-1],edges[1:])]
    rows=[];omitted=[];spectra=[]
    for n,authored in zip(ctx['resolved'],t['notes']):
        starts=list(range(n.start_frame+1200,n.end_frame-1200-4096+1,1024))
        if not starts:omitted.append(dict(note_id=authored['index'],reason='Too short for171ms window and50ms margins'));continue
        string=next(s for s in d.strings if s.id==n.string_event.string)
        for start in starts:
            stop=start+4096;points=f0[(f0[:,0]>=start)&(f0[:,0]<stop)]
            points=points[(points[:,1]>0)&(np.abs(1200*np.log2(np.maximum(points[:,1],1e-12)/authored['hz']))<=100)]
            if len(points)<3 or np.max(np.diff(np.r_[start,points[:,0],stop]))>960:
                omitted.append(dict(note_id=authored['index'],start=start,reason='Insufficient reference F0 coverage'));continue
            span=next(excitation_spans(d,(n,),AudioBlock(start,4096,ctx['frames'])))
            actual,_=bowed_frequencies(span,string);ranges={'reference':(float(points[:,1].min()),float(points[:,1].max())),'model':(float(actual.min()),float(actual.max()))}
            try:values={name:analyzer.analyze(wave[start:stop],ranges[name]) for name,wave in (('reference',ref),('model',ctx['tagged']))}
            except ValueError as e:omitted.append(dict(note_id=authored['index'],start=start,reason=str(e)));continue
            packed={};rawspec={}
            for name,v in values.items():
                spec=v.pop('spectrum_share');rawspec[name]=spec;v['absolute_band_shares']=[float(spec[m].sum()) for m in band_masks];packed[name]=v
            a=np.array(packed['reference']['absolute_band_shares']);b=np.array(packed['model']['absolute_band_shares'])
            row=dict(note_id=authored['index'],pitch=n.pitch,start=start,stop=stop,reference_seconds=start/24000,render_f0_ranges=ranges,
                absolute_shape_error=float(np.mean(np.abs(10*np.log10(np.maximum(a,1e-8)/np.maximum(b,1e-8))))),**packed)
            rows.append(row);spectra.append(rawspec)
    if not rows:raise ValueError('No qualified interiors')
    groups={}
    for row in rows:groups.setdefault(row['note_id'],[]).append(row)
    summaries={}
    for name in ('reference','model'):
        def note_mean(key):return float(np.mean([np.mean([r[name][key] for r in rr]) for rr in groups.values()]))
        harmonics=[]
        for h in range(16):
            vals=[[r[name]['harmonic_shares'][h] for r in rr if r[name]['harmonic_shares'][h] is not None] for rr in groups.values()]
            means=[float(np.mean(v)) for v in vals if v];harmonics.append(dict(share=float(np.mean(means)) if means else None,notes=len(means)))
        summaries[name]=dict(first16=harmonics,off_share=note_mean('off_share'),first16_union_share=note_mean('first16_union_share'),higher_harmonic_exclusive_share=note_mean('higher_harmonic_exclusive_share'),
            absolute_band_shares=np.mean([np.mean([r[name]['absolute_band_shares'] for r in rr],axis=0) for rr in groups.values()],axis=0).tolist())
    # Unique support, retaining overlapping FFT count separately.
    intervals=sorted((r['start'],r['stop']) for r in rows);merged=[]
    for lo,hi in intervals:
        if merged and lo<=merged[-1][1]:merged[-1][1]=max(hi,merged[-1][1])
        else:merged.append([lo,hi])
    note_errors={n:float(np.mean([r['absolute_shape_error'] for r in rr])) for n,rr in groups.items()}
    ordered=sorted(note_errors,key=note_errors.get);chosen=[ordered[0],*ordered[-2:]]
    model_level=d.level.as_dsp_float()*ctx['gain'];stems={name:native[name]*model_level for name in ('pitched','body','bite')}
    np.testing.assert_allclose(sum(stems.values()),ctx['tagged'],rtol=0,atol=2e-14)
    for name,wave in stems.items():sf.write(out/(name+'-phrase.wav'),wave[t['start_frame']:t['stop_frame']],24000,subtype='FLOAT')
    parts=[]
    for note_id in chosen:
        note=t['notes'][note_id];a=note['start_frame'];b=a+note['duration_frames']
        for wave in (ref,ctx['tagged']):
            clip=wave[a:b].copy();edge=min(120,len(clip)//2);clip[:edge]*=np.linspace(0,1,edge);clip[-edge:]*=np.linspace(1,0,edge);parts.extend([clip,np.zeros(9600)])
    audio=np.concatenate(parts);gain=min(1.,.9/np.max(abs(audio)));sf.write(out/'diagnostic-notes.wav',audio*gain,24000,subtype='PCM_24')
    active=np.zeros(ctx['frames'],bool)
    for n in ctx['notes']:active[n.start_frame:n.end_frame]=True
    stem_rms={name:float(np.sqrt(np.mean(w[active]**2))) for name,w in stems.items()}
    report=dict(notes=len(groups),note_ids=sorted(groups),windows=len(rows),unique_seconds=sum(b-a for a,b in merged)/24000,
        qualified_off_windows=sum(r['reference']['off_share_qualified'] and r['model']['off_share_qualified'] for r in rows),summary=summaries,absolute_band_edges=edges.tolist(),
        selected_examples=chosen,example_order='Lowest-discrepancy note then two highest; each reference then model; same inherited gain.',
        stem_rms=stem_rms,rows=rows,omitted=omitted,limits=['Harmonic amplitude differences do not identify a unique source/body cause.',
        'Off-harmonic energy can include modulation, previous-note/room tails, pitch variation or noise; it is not proof of another voice.',
        'Per-waveform pitch masks use published reference F0 and actual model bend/vibrato trajectories. Unresolved harmonic attribution retained as null.',
        'Absolute-frequency patterns use differing note fundamentals but sparse register; cannot recover measured body response.'])
    save(out/'report.json',report)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(11,8))
    for name,color in (('reference','#bd6a2c'),('model','#356c9b')):
        y=[h['share'] if h['share'] is not None else np.nan for h in summaries[name]['first16']]
        axes[0].plot(range(1,17),100*np.array(y),'o-',label=name,color=color)
        axes[1].plot(np.sqrt(edges[:-1]*edges[1:]),100*np.array(summaries[name]['absolute_band_shares']),'o-',label=name,color=color)
    axes[0].set(xlabel='Harmonic number',ylabel='Share of80–8000Hz energy (%)',title='Note-balanced harmonic balance (unresolved measurements omitted)')
    axes[1].set(xscale='log',xlabel='Absolute frequency (Hz)',ylabel='Share of80–8000Hz energy (%)',title='Absolute-frequency balance across eligible notes')
    for ax in axes:ax.legend();ax.grid(alpha=.2)
    fig.suptitle(f"Violin sustained interiors: {len(groups)} notes, {report['unique_seconds']:.2f}s unique support\nReference versus frozen source/body model; descriptive, not a recovered resonance")
    fig.tight_layout();fig.savefig(out/'balance.png',dpi=170);plt.close(fig)
    fig,axes=plt.subplots(len(chosen),1,figsize=(11,8))
    for ax,note_id in zip(axes,chosen):
        indexes=[i for i,r in enumerate(rows) if r['note_id']==note_id]
        for name,color in (('reference','#bd6a2c'),('model','#356c9b')):
            power=np.mean([spectra[i][name] for i in indexes],axis=0)
            ax.plot(freq,10*np.log10(np.maximum(power,1e-10)),label=name,color=color,linewidth=.8)
        ax.set(xlim=(80,6000),ylim=(-80,0),xlabel='Hz',ylabel='Normalized bin power(dB)',title=f'Note{note_id}, MIDI{t["notes"][note_id]["pitch"]}');ax.legend();ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(out/'example-spectra.png',dpi=170);plt.close(fig)
    audit(parent);save(out/'complete.json',{str(x.relative_to(out)):digest(x) for x in sorted(out.rglob('*')) if x.is_file()})
    print(json.dumps({k:report[k] for k in ('notes','windows','unique_seconds','qualified_off_windows','summary','stem_rms','selected_examples')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True);a=s.add_parser('analyze');a.add_argument('parent',type=Path);a.add_argument('output',type=Path);args=p.parse_args();study(args.parent,args.output)
