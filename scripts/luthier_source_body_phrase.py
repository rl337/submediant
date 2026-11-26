"""Source/body factorial with one frozen, body-derived STFT correction."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from pyiv import get_injector
from scripts import luthier_phrase_combo_study as parent
from scripts import luthier_source_inference_study as archive
from scripts.luthier_crispness_study import read
from scripts.urmp_phrase_study import save,digest
from scripts.bowed_source_response_study import NativeProbe,SourceStudyConfig
from submediant.luthier_harmonic_combo import HarmonicCombo,HarmonicComboOptions
from submediant.luthier_phrase_combo import PhraseComboConfig,PhraseCombo
from submediant.luthier_violin_candidate import ViolinKernelRenderer
from submediant.bowed_source_response import SourceResponseModel
from submediant.bowed_physics import definition
from submediant.bowed_performance import BowedNote,BowTechnique
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.performance_model import BendPoint
from submediant.phrase_directions import BeatClock
from submediant.instrument_description import canonical_json
from submediant.audio_component import BlockOptions
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.reference_energy_bands import ReferenceBandAnalyzer

class CapturedCombo(HarmonicCombo):
    def __init__(self,options:HarmonicComboOptions):
        super().__init__(options);self.fields=[]
    def gain_field(self,state,kind,strength):
        bank,meta=super().gain_field(state,kind,strength)
        self.fields.append((np.rint(state['t']*24000/256).astype(int),bank.copy()))
        return bank,meta

class CaptureConfig(PhraseComboConfig):
    def get_harmonic_combo_class(self):return CapturedCombo

def stft(x):return signal.stft(x,fs=24000,window='hann',nperseg=2048,noverlap=1792,boundary='zeros',padded=True)[2]

def apply_frozen(x,bank,scalar):
    z=stft(x)
    if z.shape[-2:]!=bank.shape or not np.isfinite(bank).all() or not np.isfinite(scalar) or scalar<=0:raise ValueError('Incompatible frozen correction')
    y=signal.istft(z*np.exp(bank),fs=24000,window='hann',nperseg=2048,noverlap=1792,boundary=True)[1][...,:x.shape[-1]]
    return y*scalar

def register(source,out):
    if out.exists():raise ValueError('Preserve prior artifacts')
    p=parent.audit(source);archive.verify(source);out.mkdir(parents=True)
    files=[source/'complete.json',source/'protocol.json',source/'receiver-waves.npz',source/'reference-raw.wav',Path(p['expression'])/'violin-controls.json']
    save(out/'protocol.json',dict(version='source-body-phrase-v1',parent=str(source),inputs={str(f):digest(f) for f in files},code=archive.archive(out),archiveHash=digest(out/'source.zip'),
        arms=['source','body','source-corrected','body-corrected'],
        method='Same22.08s Spring performance, same70pitch/AMcontrols. Freeze final body-derived loggain bank and its originalfourreceiverenergy scalar before source processing. S,B,cT(S),cT(B); no source-specific analysis/masks/normalization in T. Identical2048Hann/256hop/padding/origin/inverse. Finalbank captures noteownership/reliablemask/clipping/interpolation. No refit or selection.',
        checks='Exact previousbodycorrected replay; independent captured-bank bodyreconstruction; source→kernel reproduces previousbodybaseline; sourceblock137exact; frozenfilehash unchanged aftersource processing; unitySTFTcontrols.',
        playback='Raw arrays and diagnostics retained. One active-RMS gain perarm toreference thenonecommon4xoversampledpeakheadroom, identical10msedgefades, nolimiter. Playback removesleveldifference; cannot identify physicalcause.',
        limits=p['limits']+['Raw source is stylized pitched excitation, not a recording of an isolated physical string. Applying a body-derived correction to source is an interaction control, not the source optimal correction. Preserve body latency; no waveform alignment.'],budget='Two source renders, one kernelrender, one body-based gain capture, four fixed factorial arms'))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def audit(out,live=False):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Registration changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h:raise ValueError('Input changed')
    parent.audit(Path(p['parent']));archive.verify(Path(p['parent']))
    if live:
        for f,h in p['code'].items():
            if digest(Path(f))!=h:raise ValueError('Implementation changed')
    return p

def run(out):
    p=audit(out,True);old=Path(p['parent']);pp=read(old/'protocol.json');track=pp['track'];lo,hi=track['start_frame'],track['stop_frame']
    controls=read(Path(pp['expression'])/'violin-controls.json');by_id={n['index']:n for n in controls['notes']};events=track['notes'];local=[]
    ref,rate=sf.read(old/'reference-raw.wav');assert rate==24000
    with np.load(old/'receiver-waves.npz') as a:body=a['baseline'];previous=a['both']
    for n in events:
        b=by_id[n['index']]['bends'];local.append(dict(index=n['index'],start=n['start_frame']-lo,end=n['start_frame']-lo+n['duration_frames'],pitch_frames=[v['offset_frames'] for v in b],pitch_hz=[440*2**((n['pitch']-69+v['semitones'])/12) for v in b]))
    inj=get_injector(CaptureConfig());engine=inj.inject(PhraseCombo);capture=inj.inject(HarmonicCombo)
    corrected,proof=engine.render(ref,body,local);np.testing.assert_array_equal(corrected,previous)
    bank=np.zeros(stft(body).shape[-2:]);owned=np.zeros(bank.shape[1],bool)
    for ix,field in capture.fields:
        if owned[ix].any():raise ValueError('Overlapping final gain fields')
        bank[:,ix]=field;owned[ix]=True
    scalar=proof['energyCompensation'];np.testing.assert_array_equal(apply_frozen(body,bank,scalar),previous)
    np.savez_compressed(out/'frozen-correction.npz',loggain=bank,energyScalar=scalar,owned=owned)
    pin=digest(out/'frozen-correction.npz');save(out/'freeze.json',dict(sha256=pin,bodyScalar=scalar,sourceIndependent=True,originalBodyReplayExact=True))
    print('Frozen final bank; body replay exact',flush=True)
    bundle=Path(pp['bundle']);candidate=read(bundle/'candidate.json');model=SourceResponseModel.parse(canonical_json(candidate['source']));d=definition(model);probe=NativeProbe()
    notes=tuple(BowedNote(f"phrase-{n['index']}",n['start_frame'],n['duration_frames'],n['pitch'],.7,'melody',bends=tuple(BendPoint(**v) for v in by_id[n['index']]['bends']),bow=BowTechnique(string=n['string'],amplitude=BowAmplitudeShape.from_dict(by_id[n['index']]['amplitude']))) for n in events)
    resolved=probe.performer.resolve(d,notes,(),BeatClock(120));frames=hi+96000
    drive=probe.factory.create(d).process(resolved,{},frames).outputs['pitched']*d.level.as_dsp_float()
    class Tiny(SourceStudyConfig):
        def get_block_options(self):return BlockOptions(137)
    other=get_injector(Tiny()).inject(BowedInstrumentFactory).create(d).process(resolved,{},frames).outputs['pitched']*d.level.as_dsp_float();np.testing.assert_array_equal(drive,other)
    generated=inj.inject(ViolinKernelRenderer).render(drive,np.load(bundle/'kernel.npy'))*candidate['recordingGain'];np.testing.assert_array_equal(generated[:,lo:hi],body)
    source=drive[lo:hi]*candidate['recordingGain']
    arms={'source':source,'body':body[0],'source-corrected':apply_frozen(source,bank,scalar),'body-corrected':previous[0]}
    if digest(out/'frozen-correction.npz')!=pin:raise ValueError('Frozen correction changed')
    unity={name:float(abs(apply_frozen(x,np.zeros_like(bank),1.)-x).max()) for name,x in arms.items()}
    if max(unity.values())>1e-12:raise ValueError('STFT unity reconstruction failed')
    np.savez_compressed(out/'raw-arms.npz',reference=ref,**arms)
    active=np.zeros(len(ref),bool)
    for e in local:active[e['start']:e['end']]=True
    metric_gain=min(1.,.9/max(abs(ref).max(),*[abs(x).max() for x in arms.values()],1e-30));bands=inj.inject(ReferenceBandAnalyzer);ra=bands.energy.analyze_samples(ref*metric_gain,sample_rate=24000);schema=bands.fit(ra)
    diag={};audio={'reference':ref};levels={}
    for name,x in arms.items():
        obs=bands.energy.analyze_samples(x*metric_gain,sample_rate=24000);rp=ra.mean_power_spectrum;qp=obs.mean_power_spectrum
        diag[name]=dict(percentiles=bands.compare_analyses(ra,obs,schema),shapeDistance=float(100*np.sqrt(.5*np.sum((np.sqrt(rp/rp.sum())-np.sqrt(qp/qp.sum()))**2))),rawActiveRms=float(np.sqrt(np.mean(x[active]**2))),rawPeak=float(abs(x).max()))
        level=float(np.sqrt(np.mean(ref[active]**2)/np.mean(x[active]**2)));audio[name]=x*level;levels[name]=level;sf.write(out/f'{name}-raw.wav',x,24000,subtype='FLOAT')
    peak=max(float(abs(signal.resample_poly(x,4,1)).max()) for x in audio.values());headroom=min(1.,.9/max(peak,1e-30));fade=np.ones(len(ref));fade[:240]=np.linspace(0,1,240);fade[-240:]=np.linspace(1,0,240)
    for name,x in audio.items():sf.write(out/f'{name}.wav',x*headroom*fade,24000,subtype='PCM_24')
    save(out/'diagnostics.json',diag);save(out/'checks.json',dict(exactSourceBlock137=True,exactSourceThroughBody=True,exactPreviousCorrectedBody=True,frozenCorrectionHash=pin,bodyEnergyScalar=scalar,unityMaximumErrors=unity,playbackGains=levels,commonHeadroom=headroom,oversampledPeakBeforeHeadroom=peak,metricCommonGain=metric_gain,seconds=len(ref)/24000))
    bodyhtml='<!doctype html><meta charset="utf-8"><title>Violin source versus body</title><style>body{font:17px system-ui;max-width:1100px;margin:35px auto;padding:20px;line-height:1.6}audio{width:100%}.grid{display:grid;grid-template-columns:1fr 1fr;gap:25px}@media(max-width:700px){.grid{display:block}}</style><h1>Where does the watery quality enter?</h1><p>The same 22-second performance, with frozen pitch and expression. All players use constant active-RMS matching and shared headroom.</p><h2>Reference</h2><audio controls src="reference.wav"></audio><div class="grid">'
    for name,title in (('source','1. Source alone'),('body','2. Source through physical body'),('source-corrected','3. Source + frozen correction'),('body-corrected','4. Body + same frozen correction')):
        bodyhtml+=f'<section><h2>{title}</h2><audio controls src="{name}.wav"></audio></section>'
    bodyhtml+='</div><p>Compare 1→2 for the body’s effect without correction, 1→3 for correction on the source, and 2→4 for correction on the body output. Version 4 reproduces the previous combined audio before playback scaling. The identical final time/frequency gain bank and body-derived energy scalar are applied to both corrected arms—no source refit or processing normalization.</p><p>The raw source is a stylized excitation, not a physical isolated-string recording. This experiment locates audible differences within this pipeline; it cannot alone establish that the body physics is wrong. A body-derived correction may be unsuitable for source-only audio. Lower spectral error is not a watery-quality score.</p><p>Raw signals and reference-percentile diagnostics retain level differences removed for listening. Existing geometry, recording, licensing and high-frequency body limitations remain.</p><p><a href="diagnostics.json">Percentile and raw-level diagnostics</a> · <a href="checks.json">Exact replay, frozen gains and playback factors</a> · <a href="protocol.json">Protocol</a></p>'
    (out/'report.html').write_text(bodyhtml);audit(out);archive.finish(out);print(out/'report.html')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True);r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for n in ('run','audit'):sub.add_parser(n).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent.resolve(),a.output.resolve())
    elif a.command=='run':run(a.output.resolve())
    else:audit(a.output.resolve());archive.verify(a.output.resolve());print('Audit passed')

if __name__=='__main__':main()
