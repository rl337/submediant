"""Verify and summarize an auto-modeler run without changing its frozen files."""
import argparse
from pathlib import Path
import json
from hashlib import sha256
import zipfile


def report(directory):
    complete=json.loads((directory/'complete.json').read_text())
    for name in ('model','report'):
        if sha256((directory/f'{name}.json').read_bytes()).hexdigest()!=complete[f'{name}_sha256']:
            raise ValueError(name+' digest mismatch')
    model=json.loads((directory/'model.json').read_text());data=json.loads((directory/'report.json').read_text())
    if model['identity']!=complete['model_identity'] or data['model_identity']!=model['identity']:raise ValueError('Model identity mismatch')
    with zipfile.ZipFile(directory/'source.zip') as archive:
        for name,digest in data['code_sha256'].items():
            if sha256(archive.read(name)).hexdigest()!=digest:raise ValueError('Source archive mismatch: '+name)
    rows=data.get('rows',[])
    for row in rows:
        print(json.dumps(dict(pitch=row['pitch'],status=row['status'],
            metrics={k:[row['baseline'][k],row['fitted'][k]] for k in ('loss','absolute_l1_pp','relative_l1_pp','rms_error_db','late_error_db')},
            trials=[dict(converged=t.get('converged',False),loss=t.get('loss'),bounds=[b['name'] for b in t.get('bounds',[]) if b['at_bound']]) for t in row['trials']])))
    if rows:
        baseline=sum(r['baseline']['loss'] for r in rows)/len(rows);fitted=sum(r['fitted']['loss'] for r in rows)/len(rows)
        print(json.dumps(dict(mean_baseline_loss=baseline,mean_fitted_loss=fitted,reduction_percent=100*(1-fitted/baseline),
            actual_residual_calls=data['actual_residual_calls'],qualification=data['qualification'])))
    print('Verified completed model, report and source archive.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    report(parser.parse_args().directory)
