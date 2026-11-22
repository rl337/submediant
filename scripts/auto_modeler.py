"""Validate, compile, fit and render bounded JSON instrument hypotheses."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import wave
import platform
import zipfile
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.sonic_model import SonicModel,SonicModelRenderer,SonicModelConfig,digest

ROOT=Path(__file__).resolve().parents[1]


def read_json(path):
    require(path.stat().st_size<=1_000_000,'JSON file exceeds 1 MB')
    return path.read_text()


def write_new(path,value):
    with path.open('x') as out:out.write(json.dumps(value,indent=2,allow_nan=False)+'\n')


def read_clip(path,expected):
    require(path.is_file() and path.stat().st_size<=200000,'Reference clip exceeds size bound')
    raw=path.read_bytes();require(sha256(raw).hexdigest()==expected,'Reference hash mismatch')
    import io
    with wave.open(io.BytesIO(raw),'rb') as source:
        require(source.getframerate()==24000 and source.getnchannels()==1 and source.getnframes()==48000
                and source.getsampwidth() in (2,4) and source.getcomptype()=='NONE','Expected two-second 24 kHz mono PCM16/32 WAV')
        width=source.getsampwidth();frames=source.readframes(48000)
        require(len(frames)==48000*width,'Truncated reference PCM')
    return np.frombuffer(frames,dtype='<i2' if width==2 else '<i4').astype(float)/(2**(8*width-1))


def wav_file(path,samples,width=2):
    require(np.isfinite(samples).all() and max(abs(samples))<1,'WAV exceeds fixed-gain headroom')
    with path.open('xb') as target:
        with wave.open(target,'wb') as output:
            output.setnchannels(1);output.setsampwidth(width);output.setframerate(24000)
            output.writeframes(np.rint(samples*(2**(8*width-1)-1)).astype('<i2' if width==2 else '<i4').tobytes())


def render(model_path,output):
    model=SonicModel.parse(read_json(model_path));renderer=get_injector(SonicModelConfig()).inject(SonicModelRenderer)
    # Explicit common score, one strike every 0.75 seconds, strength 0.8.
    events=[(i*18000,n.pitch,.8) for i,n in enumerate(model.notes)]
    kernels={n.pitch:renderer.render(model,n.pitch) for n in model.notes}
    samples=np.zeros(max(start+len(kernels[p]) for start,p,_ in events))
    for start,p,strength in events:samples[start:start+len(kernels[p])]+=strength*kernels[p]
    wav_file(output,samples)
    print(json.dumps(dict(model_identity=model.identity,events=events,frames=len(samples),peak=float(abs(samples).max()),
        wav_sha256=sha256(output.read_bytes()).hexdigest(),file=str(output))))


def source_snapshot():
    paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__).resolve(),ROOT/'scripts/instrument_study.py']
    return {str(p.relative_to(ROOT)):p.read_bytes() for p in paths}


def execute(action,request_path,output):
    from submediant.bar_auto_modeler import ModelRequest,BarAutoModeler,AutoModelerConfig
    request=ModelRequest(read_json(request_path));service=get_injector(AutoModelerConfig()).inject(BarAutoModeler)
    prior,geometry=service.compile(request)
    if action=='validate':
        print(json.dumps(dict(request_identity=request.identity,pitches=[n.pitch for n in prior.notes],geometry=geometry)));return
    require(output is not None,'Output directory required')
    require(not output.exists(),'Output exists; preserve prior evidence')
    references={}
    if action=='fit':
        # Request count (<=24), per-file size and metadata bound allocation.
        for n in request.data['notes']:
            r=n['reference'];require(r is not None,'Fit requires a reference for every pitch')
            references[n['pitch']]=read_clip(request_path.parent/r['path'],r['sha256'])
    snapshot=source_snapshot()
    import scipy
    environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    output.mkdir(parents=True,exist_ok=False)
    with (output/'request.json').open('x') as out:out.write(request.json+'\n')
    with zipfile.ZipFile(output/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,contents in snapshot.items():archive.writestr(name,contents)
    try:
        if action=='fit':model,report=service.fit(request,references)
        else:
            model=prior;report=dict(implementation=service.implementation_id,geometry=geometry,request=request.data,
                model_identity=model.identity,qualification='Prior compilation only; no reference fitting or acoustic validation.')
        require(source_snapshot()==snapshot,'Source changed during modeling')
        if action=='fit':
            for n in request.data['notes']:
                r=n['reference'];read_clip(request_path.parent/r['path'],r['sha256'])
        report.update(environment=environment,request_origin=str(request_path.resolve()),
            code_sha256={name:sha256(contents).hexdigest() for name,contents in snapshot.items()})
        # The model has an independent content identity; envelope binds report.
        write_new(output/'report.json',report)
        for name,value in (('prior.json',prior),('model.json',model)):
            payload=value.to_json();restored=SonicModel.parse(payload)
            for a,b in zip(value.notes,restored.notes):
                require(np.array_equal(service.renderer.render(a.response).samples,service.renderer.render(b.response).samples),'Model round-trip changed audio')
            with (output/name).open('x') as out:out.write(payload+'\n')
        write_new(output/'complete.json',dict(model_identity=model.identity,report_sha256=sha256((output/'report.json').read_bytes()).hexdigest(),
            model_sha256=sha256((output/'model.json').read_bytes()).hexdigest(),status='complete'))
        print(json.dumps(dict(model_identity=model.identity,output=str(output),
            notes=[dict(pitch=r['pitch'],status=r['status'],baseline=r['baseline']['loss'],fitted=r['fitted']['loss']) for r in report.get('rows',[])],
            actual_residual_calls=report.get('actual_residual_calls',0))))
    except BaseException as exc:
        write_new(output/'failed.json',dict(status='incomplete',error=str(exc)));raise


def prepare_marimba(output):
    """Dataset-specific adapter; the modeler itself never reads study archives."""
    from submediant.marimba_reference import read_marimba_scale
    from submediant.bar_auto_modeler import ModelRequest,UNKNOWN
    from scripts.report_marimba_geometry import verify
    geometry_dir=ROOT/'build/marimba-geometry-v2';verify(geometry_dir)
    geometry=json.loads((geometry_dir/'fit.json').read_text());previous=json.loads((ROOT/'build/marimba-transfer-v1/fit.freeze.json').read_text())
    initial=previous['fit']['candidates']['tuned-marimba']['profile']
    source_path=ROOT/'.env/data/marimba-transfer-v1/Marimba.yarn.mf.C3B3.aif'
    expected=json.loads((geometry_dir/'peaks.json').read_text())['sources'][0]
    require(sha256(source_path.read_bytes()).hexdigest()==expected['sha256'],'Original source changed')
    hits,provenance=read_marimba_scale(source_path,48);lookup={h.pitch:h for h in hits}
    output.mkdir(parents=True,exist_ok=False);notes=[]
    for row in geometry['notes']:
        if 'fit' not in row:continue
        hit=lookup[row['pitch']];clip=output/f'note-{hit.pitch}.wav';wav_file(clip,hit.samples,4)
        notes.append(dict(pitch=hit.pitch,fundamentalHz=row['modes'][0]['hz'],
            frequencyEvidence='Mean of two persistent spectral peak estimates in the previous exploratory geometry study; not an independent measurement.',
            reference=dict(path=clip.name,sha256=sha256(clip.read_bytes()).hexdigest(),
                source='University of Iowa Marimba.yarn.mf.C3B3.aif; original SHA256 '+expected['sha256'],
                license='Iowa MIS states project use permission; no standard redistribution license established. Local analysis only; no source clips packaged.',
                processing='Original 96kHz stereo PCM24, arithmetic mean, scipy resample_poly to 24kHz; no normalization. Two-second onset crop from source-provenance.json. Export round(sample*(2^31-1)) to PCM32.')))
    request=dict(format='submediant.bar-model-request',version=1,modelId='marimba-effective-study',
        physicalModel=dict(family='undercut-elastic-bar',boundary='free-free',shape=geometry['shared_shape']['best']['shape'],
            shapeEvidence=dict(unit='fraction',classification='inferred-effective',source='Shared exploratory seven-note geometry fit; nonunique, selected smallest successful flat fraction. geometry fit SHA256 '+sha256((geometry_dir/'fit.json').read_bytes()).hexdigest()),
            scalePolicy='declared-fundamental',unknownDimensions={key:None for key in UNKNOWN}),notes=notes,
        initialAcoustics={key:initial[key] for key in ('gains','t60_seconds','contact_tau_seconds','level')},
        initialEvidence='Prior tuned-marimba effective fit from previously examined Iowa recordings; not an independent baseline or measured material damping.',maxEvaluations=40)
    validated=ModelRequest(json.dumps(request));write_new(output/'request.json',validated.data)
    write_new(output/'source-provenance.json',dict(original_source=provenance,excluded_pitches=[r['pitch'] for r in geometry['notes'] if 'fit' not in r],
        status='All recordings previously examined; seven qualified pitches only; all optimization in-sample.'))
    print(str(output/'request.json'))


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    for action in ('validate','compile','fit'):
        p=commands.add_parser(action);p.add_argument('request',type=Path)
        if action!='validate':p.add_argument('output',type=Path)
    p=commands.add_parser('render');p.add_argument('model',type=Path);p.add_argument('output',type=Path)
    p=commands.add_parser('prepare-marimba');p.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.action=='prepare-marimba':prepare_marimba(args.output)
    elif args.action=='render':render(args.model,args.output)
    else:execute(args.action,args.request,getattr(args,'output',None))
