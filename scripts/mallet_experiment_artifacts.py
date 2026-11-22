"""Archive or summarize a mallet experiment without decoding reference audio.

python scripts/mallet_experiment_artifacts.py archive build/mallet-transfer-v2
python scripts/mallet_experiment_artifacts.py summary build/mallet-transfer-v2
python scripts/mallet_experiment_artifacts.py compare-freezes OLD_RUN NEW_RUN
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(path.read_text())


def checked_run(path):
    resolved=path.resolve()
    if not resolved.is_relative_to((ROOT/'build').resolve()):
        raise ValueError('Experiment artifacts must be below build/')
    return resolved


def archive(run):
    frozen=load(run/'fit.freeze.json')
    protocol_name=f"docs/inspiration/{frozen['protocol']['version']}.protocol.json"
    files=dict(frozen['code_sha256']);files[protocol_name]=frozen['protocol_sha256']
    files['scripts/mallet_experiment_artifacts.py']=sha256(Path(__file__).read_bytes()).hexdigest()
    snapshot=run/'frozen-source'
    for relative,digest in files.items():
        source=ROOT/relative;payload=source.read_bytes()
        if sha256(payload).hexdigest()!=digest:raise ValueError(f'Frozen source changed: {relative}')
        destination=snapshot/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists() and destination.read_bytes()!=payload:
            raise ValueError(f'Refusing to replace a different source snapshot: {relative}')
        if not destination.exists():destination.write_bytes(payload)
    manifest=dict(freeze_sha256=frozen['freeze_sha256'],files=files,
        qualification='Source/archive only; reference recordings were not opened or copied')
    (run/'source-archive.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(archived_files=len(files),directory=str(snapshot),freeze_sha256=frozen['freeze_sha256']),indent=2))


def summary(run):
    frozen=load(run/'fit.freeze.json');fitted=frozen['fit']
    result=dict(protocol=frozen['protocol']['version'],freeze_sha256=frozen['freeze_sha256'],
        validation_ranking=fitted['validation_ranking'],training_tuning_cents=fitted['training_tuning_cents'],
        candidates={kind:dict(parameters=item['parameters'],nfev=item['nfev'],converged=item['converged'],
            bound_indices=[b['index'] for b in item['parameter_bounds'] if b['at_bound']],
            validation_contrast_loss=item['validation']['mean_contrast_loss']) for kind,item in fitted['candidates'].items()},
        test_opened=(run/'test-access.json').exists())
    if (run/'evaluation.json').exists():
        evaluation=load(run/'evaluation.json')
        result['evaluation']=dict(outcome=evaluation['outcome'],quality_failures=evaluation['quality_failures'],
            losses={kind:item.get('mean_contrast_loss',item.get('error')) for kind,item in evaluation.get('candidates',{}).items()},
            paired_comparisons=evaluation.get('paired_comparisons',{}),
            per_pitch_losses={kind:[dict(pitch=row['pitch'],loss=row['contrast_loss'],
                rendition_loss=row['rendition_loss'],pitch_error_cents=row['pitch_error_cents']) for row in item.get('rows',[])]
                for kind,item in evaluation.get('candidates',{}).items()})
    print(json.dumps(result,indent=2,allow_nan=False))


def compare_freezes(first,second):
    a=load(first/'fit.freeze.json');b=load(second/'fit.freeze.json')
    result=dict(first_protocol=a['protocol']['version'],second_protocol=b['protocol']['version'],
        parameter_equality={kind:a['fit']['candidates'][kind]['parameters']==item['parameters']
            for kind,item in b['fit']['candidates'].items()},
        validation_losses={kind:dict(first=a['fit']['candidates'][kind]['validation']['mean_contrast_loss'],
            second=item['validation']['mean_contrast_loss']) for kind,item in b['fit']['candidates'].items()})
    print(json.dumps(result,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('archive','summary','compare-freezes'))
    parser.add_argument('run',type=Path)
    parser.add_argument('second_run',type=Path,nargs='?')
    args=parser.parse_args();run=checked_run(args.run)
    if args.command=='archive':archive(run)
    elif args.command=='summary':summary(run)
    else:
        if args.second_run is None:parser.error('compare-freezes requires two run directories')
        compare_freezes(run,checked_run(args.second_run))


if __name__=='__main__':main()
