"""Freeze the preferred physical violin settings and audition an authored trio.

The recording-conditioned harmonic correction is deliberately benchmark-only.
This offline adapter preserves resolved score events and the native linear room.
"""
import argparse
import json
import shutil
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from pyiv import get_injector
from scripts.check_string_trio import build_session, DATA
from scripts import luthier_source_inference_study as archive
from scripts.luthier_body_pole_study import audit as audit_poles
from scripts.urmp_phrase_study import save, digest
from scripts.bowed_source_response_study import NativeProbe, SourceStudyConfig
from submediant.bowed_source_response import SourceResponseModel
from submediant.bowed_physics import definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.audio_component import BlockOptions
from submediant.component_model import SignalRef, identity
from submediant.instrument_description import canonical_json
from submediant.luthier_phrase_combo import PhraseComboConfig
from submediant.luthier_violin_candidate import ViolinKernelRenderer
from submediant.luthier_crispness import CrispnessAnalyzer
from submediant.equipment_dsp import AcousticRoom, Mixer

ROOT=Path(__file__).resolve().parents[1]
def read(p): return json.loads(p.read_text())

def register(poles,bundle,out):
    if out.exists(): raise ValueError('Preserve existing artifacts')
    audit_poles(poles);archive.verify(poles);archive.verify(bundle)
    session,_=build_session()
    files=[poles/n for n in ('complete.json','kernel-0.85.npy','bank-0p85.json','bank-0p85.npz')]
    files += [bundle/'candidate.json',bundle/'complete.json',DATA/'thread-of-dusk.song.json',DATA/'upper-string-profiles.json',ROOT/'docs/architecture/accepted-bowed-baseline.json',ROOT/'studios/cello-room.equipment.json']
    out.mkdir(parents=True)
    save(out/'protocol.json',dict(version='violin-trio-v1',poles=str(poles),bundle=str(bundle),inputs={str(f):digest(f) for f in files},code=archive.archive(out),archiveHash=digest(out/'source.zip'),
        performanceIdentity=identity(tuple((d.definition.id,d.notes) for d in session.plan.devices)),
        method='Thread of Dusk authored resolved performance. Replace violin pitched source with selected Iowa source, continuous 0.85 body kernel receiver 0, fixed recordingGain and +6dB shelf at2500Hz. Preserve authored violin level. Keep accepted viola/cello and native room/master routing. No stem normalization; common playback headroom only.',
        status='Provisional physical settings selected by listener; standalone transfer audition, not production hierarchy promotion.',
        benchmarkOnly='URMP time/frequency correction is excluded: it depends on the reference notes and timing. This is not the complete corrected sound selected in the reference comparison.',
        limits=['Missing hollow/bite quality remains unresolved.','Body dimensions and recording gain are fitted hypotheses, not measured instrument properties.','Inherited sample licensing and recording-chain qualifications remain in source candidate; no new corpus used.','Authored score expression retained; no acoustic reference or accuracy score for this trio.','Source-only tap excludes the old body and Gaussian contact noise.'],
        budget='One accepted trio, two candidate source renders at different block sizes, two identical kernel renders; no fitting.'))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))

def audit(out,live=False):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash'] or digest(out/'source.zip')!=p['archiveHash']: raise ValueError('Registration changed')
    for f,h in p['inputs'].items():
        if digest(Path(f))!=h: raise ValueError('Input changed: '+f)
    if live:
        for f,h in p['code'].items():
            if digest(Path(f))!=h: raise ValueError('Code changed: '+f)
    return p

def run(out):
    p=audit(out,True);session,accepted=build_session()
    signature=identity(tuple((d.definition.id,d.notes) for d in session.plan.devices))
    assert signature==p['performanceIdentity']
    print('Rendering accepted Thread of Dusk and capturing unchanged stems',flush=True)
    with session.export(out/'accepted-trio.wav') as result:
        assert result.wav_sha256==accepted['verification']['wavSha256']
        stems={name:np.concatenate(list(result.signals[SignalRef((name,),'out')].iter_chunks())) for name in ('violin','viola','cello','room','master')}
        baseline_frames=result.frames
    planned=next(d for d in session.plan.devices if d.definition.id=='violin')
    candidate=read(Path(p['bundle'])/'candidate.json')
    model=SourceResponseModel.parse(canonical_json(candidate['source']))
    d=definition(model,level=planned.definition.level.as_dsp_float())
    frames=baseline_frames+96000
    print('Rendering candidate with the exact resolved authored violin events',flush=True)
    probe=NativeProbe()
    drive=probe.factory.create(d).process(planned.notes,{},frames).outputs['pitched']*d.level.as_dsp_float()
    class Tiny(SourceStudyConfig):
        def get_block_options(self): return BlockOptions(137)
    other=get_injector(Tiny()).inject(BowedInstrumentFactory).create(d).process(planned.notes,{},frames).outputs['pitched']*d.level.as_dsp_float()
    np.testing.assert_array_equal(drive,other)
    kernel=np.load(Path(p['poles'])/'kernel-0.85.npy')
    engine=get_injector(PhraseComboConfig()).inject(ViolinKernelRenderer)
    body=engine.render(drive,kernel)[0]*candidate['recordingGain']
    np.testing.assert_array_equal(body,engine.render(drive,kernel)[0]*candidate['recordingGain'])
    b,a=CrispnessAnalyzer.shelf_coefficients(2500,6)
    violin=signal.lfilter(b,a,body)
    roomdef=next(d.definition for d in session.plan.devices if d.definition.id=='room')
    masterdef=next(d.definition for d in session.plan.devices if d.definition.id=='master')
    # Reject routing changes rather than silently render a different studio.
    expected={(part,'out',target,'in',1.) for part in ('violin','viola','cello') for target in ('room','master')}|{('room','out','master','in',1.)}
    assert {(c.source.device,c.source.port,c.target.device,c.target.port,c.gain.as_dsp_float()) for c in session.studio.connections}==expected
    def pad(x): return np.pad(x,(0,frames-len(x)))
    def mix(v):
        dry=v+pad(stems['viola'])+pad(stems['cello'])
        wet=AcousticRoom(roomdef).process((),{'in':dry},frames).outputs['out']
        return Mixer(masterdef).process((),{'in':dry+wet},frames).outputs['out']
    replay=mix(pad(stems['violin']))
    np.testing.assert_allclose(replay[:len(stems['master'])],stems['master'],rtol=0,atol=2e-15)
    trio=mix(violin)
    assert np.isfinite(trio).all() and np.max(abs(trio))>0
    tail=float(np.max(abs(trio[-24000:])))
    assert tail<1e-8, 'Insufficient decay tail'
    # Keep original score duration when the candidate has already decayed there.
    end=max(baseline_frames,int(np.flatnonzero(abs(trio)>1e-8)[-1])+2401)
    trio=trio[:end];violin=violin[:end]
    peak=max(float(np.max(abs(signal.resample_poly(x,4,1)))) for x in (trio,violin))
    gain=min(1.,.9/peak)
    sf.write(out/'trio.wav',trio*gain,24000,subtype='PCM_24')
    sf.write(out/'violin.wav',violin*gain,24000,subtype='PCM_24')
    np.savez_compressed(out/'raw-stems.npz',violin=violin,viola=stems['viola'],cello=stems['cello'],trio=trio)
    for n in ('kernel-0.85.npy','bank-0p85.json','bank-0p85.npz'): shutil.copyfile(Path(p['poles'])/n,out/n)
    save(out/'candidate.json',dict(format='submediant.offline-violin-trio-candidate',version=1,parent=None,status=p['status'],source=candidate['source'],bodyScale=.85,recordingGain=candidate['recordingGain'],authoredLevel=d.level.as_dsp_float(),receiverIndex=0,shelf=dict(cornerHz=2500,boostDb=6,b=list(b),a=list(a)),sampleRate=24000,processingOrder=['native resolved pitched source','authored level','continuous body kernel','fixed recording gain','continuous high shelf','native room and master'],benchmarkOnly=p['benchmarkOnly'],files={n:digest(out/n) for n in ('kernel-0.85.npy','bank-0p85.json','bank-0p85.npz')}))
    save(out/'checks.json',dict(acceptedBaselineExact=True,performanceIdentity=signature,noteCounts={q.definition.id:len(q.notes) for q in session.plan.devices if q.notes},sourceBlock137Exact=True,kernelReplayExact=True,baselineMixMaximumError=float(np.max(abs(replay[:len(stems['master'])]-stems['master']))),unchangedStems={n:identity(stems[n].tolist()) for n in ('viola','cello')},commonPlaybackGain=gain,oversampledPeakBeforeGain=peak,tailPeak=tail,seconds=len(trio)/24000,rawViolinPeak=float(np.max(abs(violin))),rawTrioPeak=float(np.max(abs(trio)))))
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Thread of Dusk — provisional violin</title><style>body{font:18px system-ui;max-width:850px;margin:40px auto;padding:20px}audio{width:100%}</style><h1>Thread of Dusk</h1><p>Provisional physical violin with the accepted viola and cello. Authored expressive score, unchanged routing.</p><audio controls src="trio.wav"></audio><h2>Violin stem</h2><audio controls src="violin.wav"></audio><p>Body modes ×0.85; +6 dB shelf at 2500 Hz. The URMP recording-dependent correction is benchmark-only and is not transferred to this score. Missing hollow/bite texture remains unresolved. No per-stem loudness matching.</p><p><a href="candidate.json">Frozen candidate</a> · <a href="checks.json">Verification</a> · <a href="protocol.json">Protocol and limitations</a></p>')
    audit(out);archive.finish(out);print(out/'trio.wav',flush=True)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('poles',type=Path);r.add_argument('bundle',type=Path);r.add_argument('output',type=Path)
    for name in ('run','audit'): sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register': register(a.poles.resolve(),a.bundle.resolve(),a.output.resolve())
    elif a.command=='run': run(a.output.resolve())
    else: audit(a.output.resolve());archive.verify(a.output.resolve());print('Audit passed')

if __name__=='__main__':main()
