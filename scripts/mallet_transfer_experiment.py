"""Fit on C5, freeze every candidate, then evaluate untouched F4–B4 mallet pairs.

PYTHONPATH=src python scripts/mallet_transfer_experiment.py fit
PYTHONPATH=src python scripts/mallet_transfer_experiment.py evaluate
Version 2 follows the preserved, inconclusive C6 quality-gate trial. No command
downloads or decodes holdout audio while fitting.
"""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import tempfile
import wave
import numpy as np
import scipy
from pyiv import get_injector
from submediant.component_model import RATE,require
from submediant.instrument_description import canonical_json
from submediant.mallet_response_graph import MODEL_KINDS,ResponseParameters
from submediant.mallet_transfer_study import (MalletTransferConfig,MalletTransferStudy,read_scale,
                                             frozen_digest,validate_freeze)
from submediant.output_paths import check_output_paths

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'docs/inspiration/xylophone-mallet-transfer-v2.protocol.json'
def code_paths():
    package=ROOT/'src/submediant'
    selected=set(package.rglob('*.py'))
    selected.update(p for p in (package/'data').rglob('*') if p.is_file())
    selected.update((ROOT/'scripts/mallet_transfer_experiment.py',ROOT/'pyproject.toml'))
    return tuple(sorted(str(p.relative_to(ROOT)) for p in selected))


def file_hash(path):
    digest=sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda:source.read(65536),b''):digest.update(block)
    return digest.hexdigest()


def source_paths(directory):
    return {(m,r):directory/f'xylophone.{m}.mf.{r}.aif' for m in ('hardrubber','rosewood') for r in ('C5B5','F4B4')}


def identities(paths):
    return file_hash(PROTOCOL),{p:file_hash(ROOT/p) for p in code_paths()},{p.name:file_hash(p) for p in paths.values()}


def publish_json(path,document):
    require(not path.exists(),f'Refusing to overwrite experiment evidence: {path}')
    with tempfile.TemporaryDirectory(prefix='.mallet-',dir=path.parent) as directory:
        staged=Path(directory)/'document.json'
        staged.write_text(json.dumps(document,indent=2,allow_nan=False)+'\n')
        staged.replace(path)


def claim_test_access(path,document):
    # Exclusive creation is the once-only gate, including concurrent evaluations.
    try:
        with path.open('x') as marker:
            marker.write(json.dumps(document,indent=2,allow_nan=False)+'\n')
    except FileExistsError as exc:
        raise ValueError('Test access has already been claimed') from exc


def environment():
    import soundfile
    return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                soundfile=soundfile.__version__,libsndfile=soundfile.__libsndfile_version__,platform=platform.platform())


def fit(output,paths):
    require(not (output/'fit.freeze.json').exists(),'This study is already frozen; do not retrain it')
    require(not (output/'test-access.json').exists(),'Test recordings have been opened; a fresh untouched test is required for a new fit')
    protocol_hash,code_hashes,source_hashes=identities(paths)
    protocol=json.loads(PROTOCOL.read_text())
    registration=dict(protocol=protocol,protocol_sha256=protocol_hash,code_sha256=code_hashes,source_sha256=source_hashes,
        registered_utc=datetime.now(timezone.utc).isoformat(),test_audio_decoded=False,environment=environment())
    if not (output/'registration.json').exists():publish_json(output/'registration.json',registration)
    hits=[];provenance=[]
    for mallet in ('hardrubber','rosewood'):
        selected,source=read_scale(paths[mallet,'C5B5'],mallet,72)
        hits.extend(selected);provenance.append(source)
    study=get_injector(MalletTransferConfig()).inject(MalletTransferStudy)
    fitted=study.fit(tuple(hits))
    require(identities(paths)==(protocol_hash,code_hashes,source_hashes),'Inputs changed during fitting')
    document=dict(registration,development_sources=provenance,fit=fitted,
                  frozen_utc=datetime.now(timezone.utc).isoformat(),decoder_environment=environment())
    document['freeze_sha256']=frozen_digest(document)
    publish_json(output/'fit.freeze.json',document)
    print(json.dumps(dict(freeze_sha256=document['freeze_sha256'],validation_ranking=fitted['validation_ranking'],
        validation_losses={k:v['validation']['mean_contrast_loss'] for k,v in fitted['candidates'].items()}),indent=2))


def paired_comparisons(results):
    comparisons={}
    if 'error' in results['contact-pulse']:return comparisons
    contact={row['pitch']:row['contrast_loss'] for row in results['contact-pulse']['rows']}
    for alternative in ('level-only','empirical-tilt'):
        if 'error' in results[alternative]:continue
        other={row['pitch']:row['contrast_loss'] for row in results[alternative]['rows']}
        deltas=[dict(pitch=p,contact_minus_alternative=contact[p]-other[p]) for p in sorted(contact)]
        values=[row['contact_minus_alternative'] for row in deltas]
        comparisons[alternative]=dict(per_pitch=deltas,mean_difference=float(np.mean(values)),
            median_difference=float(np.median(values)),pitches_favoring_contact=sum(v<0 for v in values),
            pitches_favoring_alternative=sum(v>0 for v in values),pitches=len(values))
    return comparisons


def write_audition(path,study,parameters,pitches):
    cues=[];count=0;digest=sha256();peak=0.
    with tempfile.TemporaryDirectory(prefix='.mallet-',dir=path.parent) as directory:
        staged=Path(directory)/'audition.wav'
        with wave.open(str(staged),'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(RATE)
            for pitch in pitches:
                for mallet in ('hardrubber','rosewood'):
                    values=study.renderer.render(parameters,pitch,mallet).samples
                    cues.append(dict(pitch=pitch,mallet=mallet,start_frame=count,frames=len(values)))
                    peak=max(peak,float(np.max(np.abs(values))))
                    payload=np.rint(values*32767).astype('<i2').tobytes();out.writeframesraw(payload);digest.update(payload);count+=len(values)
                    silence=bytes(6000*2);out.writeframesraw(silence);digest.update(silence);count+=6000
        staged.replace(path)
    return dict(file=path.name,wav_sha256=file_hash(path),pcm_sha256=digest.hexdigest(),frames=count,peak=peak,cues=cues)


def evaluate(output,paths):
    freeze_path=output/'fit.freeze.json'
    require(freeze_path.exists(),'Fit/freeze is required before opening test audio')
    require(not (output/'test-access.json').exists(),'Test already opened; this command is a single frozen evaluation')
    document=json.loads(freeze_path.read_text())
    validate_freeze(document,*identities(paths))
    require(document['decoder_environment']==environment(),'Decoder or numerical environment changed since freeze')
    claim_test_access(output/'test-access.json',dict(freeze_sha256=document['freeze_sha256'],
        opened_utc=datetime.now(timezone.utc).isoformat(),policy='No fitting, alignment tuning or model selection after this point'))
    study=get_injector(MalletTransferConfig()).inject(MalletTransferStudy)
    pitches=study.options.test
    hits=[];sources=[];failures=[]
    for mallet in ('hardrubber','rosewood'):
        try:
            selected,source=read_scale(paths[mallet,'F4B4'],mallet,pitches[0],len(pitches))
            hits.extend(selected);sources.append(source)
        except (ValueError,OSError,RuntimeError) as exc:
            failures.append(dict(mallet=mallet,error=str(exc),affected_pitches=list(pitches)))
    result=dict(protocol_sha256=document['protocol_sha256'],freeze_sha256=document['freeze_sha256'],
        source_sha256=document['source_sha256'],test_sources=sources,quality_failures=failures,
        outcome='inconclusive-quality-gate' if failures else 'completed-frozen-new-register-evaluation',
        limitations=document['protocol']['open_gaps'],evaluation_pitches=list(pitches),
        prior_trial=document['protocol']['prior_trial'],extrapolation_direction='C5 to previously unexamined F4–B4, lower register',
        inference_scope='One recording session/instrument; paired pitch differences are not instrument-population evidence.')
    if not failures:
        references,anchors=study.paired_references(tuple(hits),study.options.test)
        results={};auditions={}
        for kind in MODEL_KINDS:
            parameters=ResponseParameters(**document['fit']['candidates'][kind]['parameters'])
            try:
                results[kind]=study.metrics(parameters,references,anchors,study.options.test)
                auditions[kind]=write_audition(output/f'{kind}.wav',study,parameters,(pitches[0],pitches[2],pitches[4],pitches[-1]))
            except ValueError as exc:
                results[kind]=dict(error=str(exc),affected_pitches=list(study.options.test))
        result.update(candidates=results,paired_comparisons=paired_comparisons(results),auditions=auditions)
    publish_json(output/'evaluation.json',result)
    print(json.dumps(dict(outcome=result['outcome'],quality_failures=failures,
        test_contrast_losses={k:v.get('mean_contrast_loss',v.get('error')) for k,v in result.get('candidates',{}).items()},
        paired_comparisons=result.get('paired_comparisons',{})),indent=2))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('fit','evaluate'))
    parser.add_argument('--data-dir',type=Path,default=ROOT/'.env/data/xylophone-iowa')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/mallet-transfer-v2')
    args=parser.parse_args(argv);output=args.output_dir.resolve()
    require(output.is_relative_to((ROOT/'build').resolve()) and output!=(ROOT/'build').resolve(),'Experiment artifacts belong below build/')
    paths=source_paths(args.data_dir.resolve())
    check_output_paths([PROTOCOL,*paths.values()],[output/name for name in
        ('registration.json','fit.freeze.json','test-access.json','evaluation.json',*[k+'.wav' for k in MODEL_KINDS])])
    output.mkdir(parents=True,exist_ok=True)
    if args.stage=='fit':fit(output,paths)
    else:evaluate(output,paths)


if __name__=='__main__':main()
