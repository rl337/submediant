"""Lower body poles x fixed high shelf, with frozen source and correction."""
import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from pyiv import get_injector
from scripts import luthier_source_body_phrase as previous
from scripts import luthier_source_inference_study as archive
from scripts.luthier_fixed_boundary_study import load_bank,save_bank
from scripts.urmp_phrase_study import save,digest
from scripts.luthier_crispness_study import read
from submediant.luthier_discretization import DiscretizationAnalyzer
from submediant.luthier_crispness import CrispnessAnalyzer

def scaled_bank(bank,scale):
    if scale not in (1.,.85,.7):raise ValueError('Unregistered pole scale')
    if scale==1:return bank
    w=bank.squared_frequency*scale**2;c=bank.damping*scale
    return replace(bank,squared_frequency=w,damping=c,filters=DiscretizationAnalyzer.coefficients(w,c,bank.force,24000),case_identity=sha256(f'{bank.case_identity}:pole-scale:{scale}'.encode()).hexdigest())

def register(source,out):
    if out.exists():raise ValueError('Use a new directory')
    previous.audit(source);archive.verify(source);out.mkdir(parents=True)
    save(out/'protocol.json',dict(version='body-poles-shelf-v1',parent=str(source),inputs={str(f):digest(f) for f in (source/'complete.json',source/'protocol.json',source/'frozen-correction.npz',source/'raw-arms.npz')},
        code=archive.archive(out),archiveHash=digest(out/'source.zip'),poleScales=[1.,.85,.7],shelfDb=[0.,6.,12.],shelfPoleHz=2500.,
        method='Nine fixed cells, no optimizer/winner. Everymodal omega scaled bys; squaredfrequency s²,dampingcoefficient s preserves eachmodalzeta. Force,observations,positions unchanged. This shiftsallmodes andchangesgain/compliance; not identifiedgeometry. Firstorder high shelf withfixed2500Hzpole from priorcrispnessprotocol, DC1,Nyquist10^(dB/20), causalzero-state onfullbodyprefix BEFORE unchangedfrozenSTFTcorrection andbodyderivedscalar. No condition-specific processingnormalization. Playback-only activeRMSnormalization.',
        render='Same fullprefixpitch/AMsource, finite192kbodykernel4receivers. Neutralkernelcheck, stablefilters, positiveomegas/damping, kernelstart/tailguards andnative/cache parity. Fullbodyprefix thenfixedcrop, same frozenT. Full-bandresponsesdiagnostic; bodyphysicalaccuracyabove3600Hzunverified.',
        budget='3bodykernelsets x4receivers, 9phrasevariants, small native/cache probes; preserveall failures, no retuning',limits=['Shelf is explicit spectral compensation, not a physical damping change. Pole shifts preserve modal shapes while actual geometry changes would not. Same-reference correction remains oracle information. Unknown specimen geometry/recordingchain/licensing limits inherited.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def audit(out,live=False):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Registration changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h:raise ValueError('Input changed')
    previous.audit(Path(p['parent']));archive.verify(Path(p['parent']))
    if live:
        for f,h in p['code'].items():
            if digest(Path(f))!=h:raise ValueError('Code changed')
    return p

def run(out):
    p=audit(out,True);source=Path(p['parent']);old=Path(read(source/'protocol.json')['parent']);pp=read(old/'protocol.json');track=pp['track'];lo,hi=track['start_frame'],track['stop_frame'];bundle=Path(pp['bundle'])
    controls=read(Path(pp['expression'])/'violin-controls.json');by_id={n['index']:n for n in controls['notes']};candidate=read(bundle/'candidate.json')
    model=previous.SourceResponseModel.parse(previous.canonical_json(candidate['source']));d=previous.definition(model);probe=previous.NativeProbe()
    notes=tuple(previous.BowedNote(f"phrase-{n['index']}",n['start_frame'],n['duration_frames'],n['pitch'],.7,'melody',bends=tuple(previous.BendPoint(**v) for v in by_id[n['index']]['bends']),bow=previous.BowTechnique(string=n['string'],amplitude=previous.BowAmplitudeShape.from_dict(by_id[n['index']]['amplitude']))) for n in track['notes'])
    resolved=probe.performer.resolve(d,notes,(),previous.BeatClock(120));drive=probe.factory.create(d).process(resolved,{},hi+96000).outputs['pitched']*d.level.as_dsp_float()
    with np.load(source/'raw-arms.npz') as a:ref=a['reference'];original=a['body'];oldboth=a['body-corrected'];np.testing.assert_array_equal(drive[lo:hi]*candidate['recordingGain'],a['source'])
    with np.load(source/'frozen-correction.npz') as a:frozen=a['loggain'];scalar=float(a['energyScalar'])
    # Preserve exact prior multiplication order for neutral body comparison.
    unscaled_drive=drive
    bank=load_bank(bundle/'bank');inj=get_injector(previous.PhraseComboConfig());renderer=inj.inject(previous.ViolinKernelRenderer);receivers=np.array(candidate['renderer']['receiverScenarios'])
    active=np.zeros(len(ref),bool)
    for n in track['notes']:active[n['start_frame']-lo:n['start_frame']-lo+n['duration_frames']]=True
    waves={};raw={};diagnostics={};responses={};probe_drive=np.zeros(2400);probe_drive[256]=1.;probe_drive[512:]=.1*np.sin(np.arange(1888)*.13)
    for scale in p['poleScales']:
        key=f'{scale:g}';body=scaled_bank(bank,scale);save_bank(out/('bank-'+key.replace('.','p')),body);kernel=renderer.measure(body,receivers);np.save(out/f'kernel-{key}.npy',kernel)
        if scale==1:np.testing.assert_allclose(kernel,np.load(bundle/'kernel.npy'),rtol=1e-12,atol=1e-15)
        parity=renderer.check(body,kernel,receivers,[probe_drive]);full=renderer.render(unscaled_drive,kernel)*candidate['recordingGain']
        if scale==1:np.testing.assert_allclose(full[0,lo:hi],original,rtol=1e-11,atol=1e-13)
        for boost in p['shelfDb']:
            name=f'p{key}-s{boost:g}';b,a=CrispnessAnalyzer.shelf_coefficients(p['shelfPoleHz'],boost)
            filtered=full.copy() if boost==0 else signal.lfilter(b,a,full,axis=1);crop=filtered[:,lo:hi];corrected=previous.apply_frozen(crop,frozen,scalar)
            if scale==1 and boost==0:np.testing.assert_allclose(corrected[0],oldboth,rtol=1e-11,atol=1e-13)
            np.testing.assert_array_equal(corrected,previous.apply_frozen(crop,frozen,scalar));waves[name]=corrected;raw[name]=crop
            if kernel.shape[1]>262144:raise ValueError('Transfer FFT would truncate kernel')
            hz=np.fft.rfftfreq(262144,1/24000);transfer=np.fft.rfft(kernel,n=262144,axis=1)*signal.freqz(b,a,worN=hz,fs=24000)[1][None,:]
            responses[name]=abs(transfer)
            diagnostics[name]=dict(poleScale=scale,shelfDb=boost,minimumModeHz=float(np.sqrt(body.squared_frequency.min())/(2*np.pi)),maximumModeHz=float(np.sqrt(body.squared_frequency.max())/(2*np.pi)),nativeCacheRelativeErrors=parity,kernelTailRelative=float(abs(kernel[:,-256:]).max()/abs(kernel).max()),rawPeak=float(abs(corrected).max()),rawEnergyRatioToCurrent=float(np.sum(corrected[0]**2)/np.sum(oldboth**2)),shelfCoefficients=dict(b=b.tolist(),a=a.tolist()))
            print('Rendered',name,flush=True)
    np.savez_compressed(out/'waves.npz',**waves,**{'raw-'+k:v for k,v in raw.items()});np.savez_compressed(out/'responses.npz',hz=hz,**responses)
    bands=inj.inject(previous.ReferenceBandAnalyzer);common=min(1.,.9/max(abs(ref).max(),*[abs(y[0]).max() for y in waves.values()],1e-30));ra=bands.energy.analyze_samples(ref*common,sample_rate=24000);schema=bands.fit(ra)
    audio={'reference':ref};levels={}
    for name,y in waves.items():
        qa=bands.energy.analyze_samples(y[0]*common,sample_rate=24000);rp=ra.mean_power_spectrum;qp=qa.mean_power_spectrum
        diagnostics[name].update(percentiles=bands.compare_analyses(ra,qa,schema),shapeDistance=float(100*np.sqrt(.5*np.sum((np.sqrt(rp/rp.sum())-np.sqrt(qp/qp.sum()))**2))))
        level=float(np.sqrt(np.mean(ref[active]**2)/np.mean(y[0,active]**2)));levels[name]=level;audio[name]=y[0]*level
    peak=max(float(abs(signal.resample_poly(x,4,1)).max()) for x in audio.values());headroom=min(1.,.9/max(peak,1e-30));fade=np.ones(len(ref));fade[:240]=np.linspace(0,1,240);fade[-240:]=np.linspace(1,0,240)
    for name,y in audio.items():sf.write(out/f'{name}.wav',y*headroom*fade,24000,subtype='PCM_24')
    save(out/'diagnostics.json',diagnostics);save(out/'checks.json',dict(sourceReplayExact=True,neutralBodyAndCorrectedReplayTolerance=1e-11,correctionRepeatExact=True,processingScalar=scalar,frozenCorrectionHash=digest(source/'frozen-correction.npz'),playbackGains=levels,commonHeadroom=headroom,oversampledPeakBeforeHeadroom=peak,metricCommonGain=common))
    report(out);audit(out);archive.finish(out)

def report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=read(out/'protocol.json');d=read(out/'diagnostics.json')
    with np.load(out/'responses.npz') as a:
        hz=a['hz'];fig,axes=plt.subplots(2,1,figsize=(12,8),layout='constrained')
        for scale in p['poleScales']:
            k=f'p{scale:g}-s0';axes[0].semilogx(hz[1:],20*np.log10(np.maximum(a[k][0,1:],1e-15)),label=f'Mode frequencies ×{scale:g}')
        for boost in p['shelfDb']:
            k=f'p1-s{boost:g}';axes[1].semilogx(hz[1:],20*np.log10(np.maximum(a[k][0,1:],1e-15)),label=f'Shelf +{boost:g} dB')
        for ax in axes:ax.set(xlim=(80,12000),ylim=(-70,20),xlabel='Frequency (Hz)',ylabel='Unnormalized receiver-0 transfer (dB)');ax.axvline(3600,color='gray',linestyle='--');ax.legend()
        axes[0].set_title('Lower body poles, unchanged modal damping ratios');axes[1].set_title('Fixed spectral compensation before frozen correction');fig.savefig(out/'responses.png',dpi=140);plt.close(fig)
    html='<!doctype html><meta charset="utf-8"><title>Body pole and brightness study</title><style>body{font:16px system-ui;max-width:1250px;margin:30px auto;padding:20px;line-height:1.5}audio,img{width:100%}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}@media(max-width:800px){.grid{display:block}}</style><h1>Lower body resonances versus less high-frequency attenuation</h1><p>Same expressive 22-second phrase, source, pitch/amplitude controls and frozen harmonic correction. All players use constant active-RMS matching and shared headroom. No settings were selected after listening.</p><h2>Reference</h2><audio controls src="reference.wav"></audio>'
    for scale in p['poleScales']:
        html+=f'<h2>Body-mode frequencies ×{scale:g}'+(' — current body' if scale==1 else f' — {round((1-scale)*100)}% lower')+'</h2><div class="grid">'
        for boost in p['shelfDb']:
            k=f'p{scale:g}-s{boost:g}';html+=f'<section><h3>High shelf +{boost:g} dB</h3><audio controls src="{k}.wav"></audio><p>Whole-phrase shape distance: {d[k]["shapeDistance"]:.2f}</p></section>'
        html+='</div>'
    html+='<p>Lowering modes preserves each damping ratio, not absolute decay time or compliance. This changes all modal frequencies, not just low-order modes. The shelf is an explicit compensation filter with a fixed 2500 Hz pole, not a physical damping adjustment. Both interventions act before the identical frozen correction; no per-variant refit.</p><img src="responses.png"><p>Responses are unnormalized; the dashed 3.6 kHz boundary marks the prior numerical validation range. Gains and pole changes are diagnostic, not recovered violin geometry. A lower score does not establish less watery sound. No model promotion.</p><p><a href="diagnostics.json">Percentiles, stability/cache evidence and raw gains</a> · <a href="checks.json">Replay and playback checks</a> · <a href="protocol.json">Protocol</a></p>'
    (out/'report.html').write_text(html)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True);r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for n in ('run','audit'):sub.add_parser(n).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent.resolve(),a.output.resolve())
    elif a.command=='run':run(a.output.resolve())
    else:audit(a.output.resolve());archive.verify(a.output.resolve());print('Audit passed')

if __name__=='__main__':main()
