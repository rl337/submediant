"""Strict open-string hypothesis -> portable graph model -> fixed-gain auditions."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import wave
import numpy as np
import scipy
from pyiv import get_injector
from submediant.component_model import require,identity
from submediant.plucked_string_model import (UkuleleStringRequest,PluckedStringCompiler,
    PluckedStringRenderer,PluckedStringConfig,PluckedStringModel)

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'examples/instruments/ukulele-string-probe.json'
OUTPUT=ROOT/'build/ukulele-string-probe-v1'


def read_request():
    require(SOURCE.stat().st_size<=1000000,'Request exceeds size limit')
    return UkuleleStringRequest.parse(SOURCE.read_text())


def write_wav(path,values):
    require(np.isfinite(values).all() and np.max(abs(values),initial=0)<1,'Audition headroom exceeded')
    with wave.open(str(path),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(24000)
        output.writeframes(np.rint(values*32767).astype('<i2').tobytes())


def run(action):
    injector=get_injector(PluckedStringConfig());compiler=injector.inject(PluckedStringCompiler)
    renderer=injector.inject(PluckedStringRenderer)
    request=read_request();model=compiler.compile(request)
    if action=='validate':
        print(json.dumps(dict(requestIdentity=identity(request),modelIdentity=model.identity,
            openPitches=[s.pitch for s in model.strings],retainedModes=[len(s.modes) for s in model.strings])));return
    OUTPUT.mkdir(parents=True,exist_ok=True)
    if action=='compile':
        path=OUTPUT/'model.json';path.write_text(model.to_json()+'\n');print(path);return
    require(action=='audition','Unknown ukulele action')
    from submediant.mallet_transfer_study import MalletTransferConfig,TransferFeatures
    features=get_injector(MalletTransferConfig()).inject(TransferFeatures)
    # Eight explicit plucks; identical peak initial displacement/strength and
    # gain across positions, not equal energy or per-file normalization.
    events=tuple((i*12000,f'string-{n}',.7) for i,n in enumerate((1,2,3,4,4,3,2,1)))
    records=[]
    for label,position in (('near-end',.1),('baseline',.2),('center',.5)):
        variant=compiler.compile(replace(request,pluck_fraction=position))
        frames=max(start+next(s.frames for s in variant.strings if s.id==name) for start,name,_ in events)
        require(frames<=24000*12 and len(events)<=32,'Audition placement budget exceeded')
        model_path=OUTPUT/f'{label}.model.json';model_path.write_text(variant.to_json()+'\n')
        restored=PluckedStringModel.parse(model_path.read_text())
        samples=np.zeros(frames);kernels={};renders=[];diagnostics=[]
        for string in restored.strings:
            result=renderer.render(restored,string.id);kernels[string.id]=result.samples;renders.append(result.identity)
            measured=features.measure(result.samples,440*2**((string.pitch-69)/12))
            diagnostics.append(dict(string=string.id,absoluteBandShare=measured.absolute_share.tolist(),
                relativeBandShare=measured.relative_share.tolist(),relativeCoverage=measured.coverage,
                rmsDb=measured.rms_db,lateVsEarlyDb=measured.early_late_db))
        for start,name,strength in events:
            kernel=kernels[name];samples[start:start+len(kernel)]+=kernel*strength
        wav=OUTPUT/f'{label}.wav';write_wav(wav,samples)
        records.append(dict(label=label,pluckFraction=position,modelIdentity=restored.identity,
            renderIdentities=renders,modelSha256=sha256(model_path.read_bytes()).hexdigest(),
            wavSha256=sha256(wav.read_bytes()).hexdigest(),frames=frames,peak=float(np.max(abs(samples))),
            rms=float(np.sqrt(np.mean(samples*samples))),wav=str(wav),
            diagnostics=diagnostics,
            prunedHarmonics={s.id:s.pruned_harmonics for s in restored.strings}))
    report=dict(format='submediant.ukulele-string-probe-report',version=1,requestIdentity=identity(request),
        sourceSha256=sha256(SOURCE.read_bytes()).hexdigest(),
        codeSha256={str(path.relative_to(ROOT)):sha256(path.read_bytes()).hexdigest() for path in
            (Path(__file__),ROOT/'src/submediant/plucked_string_model.py')},
        environment=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,platform=platform.platform()),
        events=events,outputScale=request.output_scale,observationFraction=request.observation_fraction,
        featureMethod=dict(implementation=features.implementation_id,absolute=features.analyzer.options.method(),
            relativeCenters=features.options.relative_centers,relativeRange=[.5,5],windowSeconds=.5,
            coverageOrder=['inside','below','above'],qualification='Existing exploratory feature protocol, not a registered fitting or holdout experiment.'),
        qualification=request.qualification,comparisons=records,
        numericalPolicy='31 modes maximum; omit >=0.98 Nyquist; linear fade over final 5% of each modal T60 support. Offline bounded arrays. FFT roundoff is environment-qualified.',
        meaning='Sonified string displacement. A graph impulse selects an initial-value response; it is not a physical force impulse. No microphone/body/radiation model.')
    (OUTPUT/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(report=str(OUTPUT/'report.json'),auditions=[r['wav'] for r in records])),flush=True)
