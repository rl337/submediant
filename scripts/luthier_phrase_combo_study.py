"""Long expressive violin audition: reference versus combined harmonic correction."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from pyiv import get_injector
from scripts import urmp_expression_study as expression
from scripts import luthier_source_inference_study as archive
from scripts.bowed_source_response_study import NativeProbe,SourceStudyConfig
from scripts.urmp_phrase_study import save,digest
from scripts.luthier_crispness_study import read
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

def register(expression_path,bundle,out):
    if out.exists():raise ValueError('Use new output directory')
    _,base,parent=expression.verify(expression_path);archive.verify(bundle);track=next(t for t in base['tracks'] if t['family']=='violin')
    inputs=[expression_path/'protocol.json',expression_path/'violin-controls.json',parent/'protocol.json',parent/'violin/reference-raw.wav',bundle/'complete.json',bundle/'candidate.json',bundle/'kernel.npy']
    out.mkdir(parents=True);save(out/'protocol.json',dict(version='phrase-combo-v1',expression=str(expression_path),bundle=str(bundle),parent=str(parent),track=track,
        inputs={str(f):digest(f) for f in inputs},code=archive.archive(out),archiveHash=digest(out/'source.zip'),
        selection='Previously frozen URMP Spring violin excerpt,22.080sec70notes; Iowa-derived exported physicalcandidate predeclared, not selected by listening. Fullstrength both only. No prior note-specific balanceFIR spliced into phrase; direct continuous source/body baseline retained.',
        performance='Existing publishedF0-derived pitch bends and amplitude curves unchanged. Native pitchedstem continuously rendered fromtimezero, four physicalbodyreceivers then fixedcrop. No old instrumentbody/contactnoise. Block137 exactsource replay. Global energycompensation after one continuousphrase STFT/inverse.',
        correction='Same harmonic-combo-v2 gain_field: staticpower shares+relativeharmonicmovement, +/-24dB, masked postclipcellnormalization, Gaussian1frame. Learn andmodify only2048sample windows fullyinside each annotatednote; minimum8 reliable windows forboth, otherwise bypass.25ms taper of eligibleframecenters. No interpolation across notes, unity elsewhere. Note-local oracle calibration, not generalization. Wholephrase gain can alter rests uniformly.',
        listening='Exactly2versions: reference thenboth. One active-RMS model gain and common headroom using4x oversampled peakestimate, no limiter. Identical10ms excerptedgefades. Baseline retained asrawfile only.',
        licensing=base.get('licensing',base.get('license','See pinned URMP parent protocol: CC0 metadata, local archive authenticity unverified')),
        limits=['Unknown actual bow pressure/direction, fingering and recording chain; inferred physical string. No new timing correction. Short notes can bypass correction. Nativebody above3.6kHz not validated. Targetconditioned amplitude reconstruction only.'],budget='One22.08s performance, two source renders (default/block137), onebodyrender, exactcorrectionreplay; no candidate search'))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def audit(out,live=False):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Registration changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h:raise ValueError('Input changed')
    archive.verify(Path(p['bundle']));expression.verify(Path(p['expression']))
    if live:
        for f,h in p['code'].items():
            if digest(Path(f))!=h:raise ValueError('Implementation changed')
    return p

def run(out):
    p=audit(out,True);track=p['track'];lo,hi=track['start_frame'],track['stop_frame'];events=track['notes'];controls=read(Path(p['expression'])/'violin-controls.json');by_id={n['index']:n for n in controls['notes']}
    bundle=Path(p['bundle']);candidate=read(bundle/'candidate.json');model=SourceResponseModel.parse(canonical_json(candidate['source']));d=definition(model);probe=NativeProbe()
    notes=tuple(BowedNote(f"phrase-{n['index']}",n['start_frame'],n['duration_frames'],n['pitch'],.7,'melody',
        bends=tuple(BendPoint(**v) for v in by_id[n['index']]['bends']),bow=BowTechnique(string=n['string'],amplitude=BowAmplitudeShape.from_dict(by_id[n['index']]['amplitude']))) for n in events)
    resolved=probe.performer.resolve(d,notes,(),BeatClock(120));frames=hi+96000
    drive=probe.factory.create(d).process(resolved,{},frames).outputs['pitched']*d.level.as_dsp_float()
    class Tiny(SourceStudyConfig):
        def get_block_options(self):return BlockOptions(137)
    replay=get_injector(Tiny()).inject(BowedInstrumentFactory).create(d).process(resolved,{},frames).outputs['pitched']*d.level.as_dsp_float()
    np.testing.assert_array_equal(drive,replay);print('Continuous source block replay passed',flush=True)
    inj=get_injector(PhraseComboConfig());renderer=inj.inject(ViolinKernelRenderer);kernel=np.load(bundle/'kernel.npy');full=renderer.render(drive,kernel)*candidate['recordingGain'];base=full[:,lo:hi]
    reference,rate=sf.read(Path(p['parent'])/'violin/reference-raw.wav');assert rate==24000 and len(reference)==hi-lo
    local=[]
    for n in events:
        b=by_id[n['index']]['bends'];local.append(dict(index=n['index'],start=n['start_frame']-lo,end=n['start_frame']-lo+n['duration_frames'],pitch_frames=[v['offset_frames'] for v in b],pitch_hz=[440*2**((n['pitch']-69+v['semitones'])/12) for v in b]))
    engine=inj.inject(PhraseCombo);both,proof=engine.render(reference,base,local);again,_=engine.render(reference,base,local);np.testing.assert_array_equal(both,again)
    np.savez_compressed(out/'receiver-waves.npz',baseline=base,both=both);sf.write(out/'baseline-raw.wav',base[0],24000,subtype='FLOAT');sf.write(out/'both-raw.wav',both[0],24000,subtype='FLOAT');sf.write(out/'reference-raw.wav',reference,24000,subtype='FLOAT')
    active=np.zeros(len(reference),bool)
    for e in local:active[e['start']:e['end']]=True
    level=float(np.sqrt(np.mean(reference[active]**2)/np.mean(both[0,active]**2)));target=both[0]*level
    peak=max(float(abs(signal.resample_poly(x,4,1)).max()) for x in (reference,target));headroom=min(1.,.9/max(peak,1e-30));fade=np.ones(len(reference));fade[:240]=np.linspace(0,1,240);fade[-240:]=np.linspace(1,0,240)
    rr=reference*headroom*fade;yy=target*headroom*fade
    sf.write(out/'reference.wav',rr,24000,subtype='PCM_24');sf.write(out/'both.wav',yy,24000,subtype='PCM_24');sf.write(out/'comparison.wav',np.r_[rr,np.zeros(24000),yy],24000,subtype='PCM_24')
    # Gain-free envelope drift separates spectral correction from playback leveling.
    drift=[]
    for start in range(0,len(reference)-960+1,240):
        b=np.mean(base[:,start:start+960]**2);v=np.mean(both[:,start:start+960]**2)
        if active[start:start+960].any() and b>1e-16:drift.append(10*np.log10(max(v,1e-30)/b))
    metric_gain=min(1.,.9/max(abs(reference).max(),abs(base[0]).max(),abs(both[0]).max(),1e-30))
    bands=inj.inject(ReferenceBandAnalyzer);ref_analysis=bands.energy.analyze_samples(reference*metric_gain,sample_rate=24000);schema=bands.fit(ref_analysis)
    diag={name:bands.compare_analyses(ref_analysis,bands.energy.analyze_samples(x*metric_gain,sample_rate=24000),schema) for name,x in (('baseline',base[0]),('both',both[0]))}
    save(out/'percentiles.json',diag);save(out/'report.json',dict(seconds=len(reference)/24000,notes=len(events),pitchTracking={status:sum(by_id[n['index']]['evidence']['pitch']['status']==status for n in events) for status in ('tracked','fallback')},
        supportedBoth=sum(n['status']=='both' for n in proof['notes']),proof=proof,block137Exact=True,correctionReplayExact=True,playbackGain=level,commonHeadroom=headroom,metricCommonGain=metric_gain,oversampledPeakBeforeHeadroom=peak,
        envelopeDriftDbRms=float(np.sqrt(np.mean(np.array(drift)**2))),envelopeDriftDbMax=float(np.max(abs(np.array(drift)))),sourcePrefixTailPeak=float(abs(full[:,-240:]).max())))
    report=read(out/'report.json');body=f'<!doctype html><meta charset="utf-8"><title>Expressive violin: reference and combined</title><style>body{{font:17px system-ui;max-width:950px;margin:35px auto;padding:20px;line-height:1.6}}audio{{width:100%}}</style><h1>Spring: expressive violin comparison</h1><p>{report["seconds"]:.2f} seconds, {report["notes"]} notes. Current Iowa-derived physical violin with frozen reference pitch and amplitude controls, plus both harmonic corrections. No recorded audio or phase is mixed into the generated version.</p><h2>Reference</h2><audio controls src="reference.wav"></audio><h2>Our model with both corrections</h2><audio controls src="both.wav"></audio><p><a href="comparison.wav">Sequential reference → both file</a></p><p>Both corrections have sufficient interior support for {report["supportedBoth"]}/{report["notes"]} notes; shorter/weak notes retain the baseline. Pitch tracking: {report["pitchTracking"]}. Continuous body ringing and a single STFT reconstruction avoid joining independently rendered notes. Playback uses constant active-RMS matching and common headroom.</p><p>This remains same-reference harmonic reconstruction, not a newly trained physical instrument. Unknown bow/fingering/recording factors and body accuracy above3.6kHz remain limitations. URMP: Li, Liu, Dinesh, Duan and Sharma (2019); pinned source metadata CC0, local archive authenticity unverified.</p><p><a href="report.json">Support, envelope drift, gains and replay checks</a> · <a href="percentiles.json">Reference-percentile diagnostics</a> · <a href="protocol.json">Protocol</a></p>'
    (out/'report.html').write_text(body);audit(out);archive.finish(out);print(out/'report.html',flush=True)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True);r=sub.add_parser('register');r.add_argument('expression',type=Path);r.add_argument('bundle',type=Path);r.add_argument('output',type=Path)
    for name in ('run','audit'):sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.expression.resolve(),a.bundle.resolve(),a.output.resolve())
    elif a.command=='run':run(a.output.resolve())
    else:audit(a.output.resolve());archive.verify(a.output.resolve());print('Audit passed')

if __name__=='__main__':main()
