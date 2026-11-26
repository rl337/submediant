"""Fixed phrase, note support and hop: window length x harmonic movement."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from pyiv import get_injector
from scripts import luthier_phrase_combo_study as parent
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save,digest
from scripts.luthier_crispness_study import read
from submediant.luthier_phrase_combo import PhraseComboConfig,PhraseComboOptions,PhraseCombo
from submediant.reference_energy_bands import ReferenceBandAnalyzer

def register(source,out):
    if out.exists():raise ValueError('Use a new output directory')
    p=parent.audit(source);archive.verify(source);out.mkdir(parents=True)
    save(out/'protocol.json',dict(version='phrase-window-v1',parent=str(source),inputs={str(f):digest(f) for f in (source/'complete.json',source/'protocol.json',source/'receiver-waves.npz',source/'reference-raw.wav',Path(p['expression'])/'violin-controls.json')},
        code=archive.archive(out),archiveHash=digest(out/'source.zip'),windows=[2048,1024,512],arms=['static','both'],hop=256,supportWindow=2048,
        method='Six presets, no selection or retuning. Same saved physical phrase baseline and reference, frozen pitch/AM, noteownership and25ms controltaper. Shared2048frame eligibility andgate coordinates for allactualFFT sizes. Same256sample hop andoneframe log smoothing. Reliability gates recalculated perresolution andcounted, not silently assumed same. Static means note-conditioned/pitch-following balance without reference harmonic-motion factors, not globallytime-invariantEQ.',
        validation='Actual unity STFT roundtrip residual before normalization perwindow; exact2048both replay vs parent; matching eligible IDs/controlframe counts acrossarms; deterministic rerender. Fullphrase fourreceiverenergy scalar, separate activeRMSplayback factors andonecommon4xpeak headroom acrossreference/allarms.',
        limits=p['limits']+['Shorter windows also change harmonic estimation and leakage, not a pure temporal-smearing test. 512Hann has poor low-register resolution. Fixedsupport excludes potential extra short-note coverage. Same-reference reconstruction, no physical-model promotion.'],budget='6 phrase transforms plus6repeat checks, no native source rerender'))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def audit(out,live=False):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Registration changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h:raise ValueError('Input changed')
    parent.audit(Path(p['parent']));archive.verify(Path(p['parent']))
    if live:
        for f,h in p['code'].items():
            if digest(Path(f))!=h:raise ValueError('Code changed')
    return p

def run(out):
    p=audit(out,True);source=Path(p['parent']);pp=read(source/'protocol.json');track=pp['track'];controls=read(Path(pp['expression'])/'violin-controls.json');by_id={n['index']:n for n in controls['notes']}
    with np.load(source/'receiver-waves.npz') as f:base=f['baseline'];previous=f['both']
    ref,rate=sf.read(source/'reference-raw.wav');assert rate==24000
    events=[];active=np.zeros(len(ref),bool)
    for n in track['notes']:
        b=by_id[n['index']]['bends'];start=n['start_frame']-track['start_frame'];end=start+n['duration_frames'];active[start:end]=True
        events.append(dict(index=n['index'],start=start,end=end,pitch_frames=[v['offset_frames'] for v in b],pitch_hz=[440*2**((n['pitch']-69+v['semitones'])/12) for v in b]))
    waves={};proofs={};signatures=[]
    for window in p['windows']:
        class Config(PhraseComboConfig):
            def get_phrase_combo_options(self):return PhraseComboOptions(window_frames=window)
        engine=get_injector(Config()).inject(PhraseCombo)
        for kind in p['arms']:
            name=f'{window}-{kind}';y,proof=engine.render(ref,base,events,kind=kind);repeat,_=engine.render(ref,base,events,kind=kind);np.testing.assert_array_equal(y,repeat)
            if name=='2048-both':np.testing.assert_array_equal(y,previous)
            signatures.append([(v['index'],v['windows'],v.get('modifiedWindows',0),v.get('reliableWindows',0)) for v in proof['notes']])
            waves[name]=y;proofs[name]=proof;print('Rendered',name,flush=True)
    if any(v!=signatures[0] for v in signatures[1:]):raise ValueError('Support differs; report and investigate rather than confound window comparison')
    np.savez_compressed(out/'receiver-waves.npz',**waves)
    bands=get_injector(PhraseComboConfig()).inject(ReferenceBandAnalyzer);gain=min(1.,.9/max(abs(ref).max(),*[abs(y[0]).max() for y in waves.values()],1e-30))
    refa=bands.energy.analyze_samples(ref*gain,sample_rate=24000);schema=bands.fit(refa);metrics={};audio={'reference':ref};factors={}
    for name,y in waves.items():
        observed=bands.energy.analyze_samples(y[0]*gain,sample_rate=24000);percentile=bands.compare_analyses(refa,observed,schema);rp=refa.mean_power_spectrum;mp=observed.mean_power_spectrum
        shape=100*np.sqrt(.5*np.sum((np.sqrt(rp/rp.sum())-np.sqrt(mp/mp.sum()))**2))
        drift=[]
        for start in range(0,len(ref)-960+1,240):
            bp=np.mean(base[:,start:start+960]**2);yp=np.mean(y[:,start:start+960]**2)
            if active[start:start+960].any() and bp>1e-16:drift.append(10*np.log10(max(yp,1e-30)/bp))
        metrics[name]=dict(percentiles=percentile,fineShapePercent=float(shape),envelopeDriftDbRms=float(np.sqrt(np.mean(np.array(drift)**2))),envelopeDriftDbMax=float(np.max(abs(np.array(drift)))),proof=proofs[name])
        level=float(np.sqrt(np.mean(ref[active]**2)/np.mean(y[0,active]**2)));audio[name]=y[0]*level;factors[name]=level
    peak=max(float(abs(signal.resample_poly(x,4,1)).max()) for x in audio.values());headroom=min(1.,.9/max(peak,1e-30));fade=np.ones(len(ref));fade[:240]=np.linspace(0,1,240);fade[-240:]=np.linspace(1,0,240)
    for name,x in audio.items():sf.write(out/f'{name}.wav',x*headroom*fade,24000,subtype='PCM_24')
    save(out/'diagnostics.json',metrics);save(out/'checks.json',dict(exactOriginalReplay=True,exactRepeats=True,commonNoteSupport=True,playbackGains=factors,commonHeadroom=headroom,oversampledPeakBeforeHeadroom=peak,metricCommonGain=gain))
    report(out);audit(out);archive.finish(out)

def report(out):
    d=read(out/'diagnostics.json');body='<!doctype html><meta charset="utf-8"><title>Violin window comparison</title><style>body{font:17px system-ui;max-width:1000px;margin:35px auto;padding:20px;line-height:1.6}audio{width:100%}.pair{display:grid;grid-template-columns:1fr 1fr;gap:25px}@media(max-width:700px){.pair{display:block}}</style><h1>Does a shorter window remove the watery quality?</h1><p>Same 22-second expressive violin performance, same 61 corrected notes, same pitch and amplitude controls. All players use constant active-RMS matching and shared headroom. Current combined version reproduces the previous audio before playback scaling exactly.</p><h2>Reference</h2><audio controls src="reference.wav"></audio>'
    for window in (2048,1024,512):
        body+=f'<h2>{window/24:.1f} ms window ({window} samples)</h2><div class="pair">'
        for kind,title in (('static','Balance only'),('both','Balance plus movement')):
            name=f'{window}-{kind}';m=d[name];body+=f'<div><h3>{title}</h3><audio controls src="{name}.wav"></audio><p>Full-phrase spectral shape distance {m["fineShapePercent"]:.2f}; envelope drift {m["envelopeDriftDbRms"]:.2f} dB RMS.</p></div>'
        body+='</div>'
    body+='<p>Balance-only still follows each note’s pitch and edge taper; it removes harmonic-amplitude movement transfer, not all time variation. Shorter windows also reduce frequency resolution and change the estimated gains. This compares complete processing variants, not isolated proof of temporal smearing. Unity-gain reconstruction is checked separately for every window, including endpoints.</p><p>The same reference supplies harmonic targets; lower spectral error does not establish less watery sound or model generalization. Body/recording/geometry limitations remain. No instrument is promoted.</p><p><a href="diagnostics.json">Percentile, gain-bound, reliability and envelope measurements</a> · <a href="checks.json">Replay, unity and support checks</a> · <a href="protocol.json">Protocol</a></p>'
    (out/'report.html').write_text(body)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True);r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for n in ('run','audit'):sub.add_parser(n).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent.resolve(),a.output.resolve())
    elif a.command=='run':run(a.output.resolve())
    else:audit(a.output.resolve());archive.verify(a.output.resolve());print('Audit passed')

if __name__=='__main__':main()
