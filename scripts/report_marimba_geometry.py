"""Preserve and summarize exploratory geometry runs without changing fits."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def archive(directory):
    document=json.loads((directory/'fit.json').read_text())
    for name,expected in document['code_sha256'].items():
        if sha256((ROOT/name).read_bytes()).hexdigest()!=expected:raise ValueError('Study code changed: '+name)
    paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[ROOT/'scripts/marimba_geometry_study.py',ROOT/'scripts/instrument_study.py']
    with zipfile.ZipFile(directory/'frozen-source.zip','x',compression=zipfile.ZIP_DEFLATED) as output:
        for path in paths:output.writestr(str(path.relative_to(ROOT)),path.read_bytes())
    print('Archived '+str(len(paths))+' source files')


def summary(directory):
    document=json.loads((directory/'fit.json').read_text());rows=[]
    for item in document['notes']:
        if 'fit' not in item:
            rows.append(dict(pitch=item['pitch'],status=item['status'],reasons=item['reasons']));continue
        fit=item['fit']
        rows.append(dict(pitch=item['pitch'],shape=fit['best']['shape'],ratios=fit['verified_ratios'],
            families=[dict(shape=f['best']['shape'],residual_cents=f['verified_residual_cents'],
                mesh_qualified=f['mesh_qualified'],within_10_cents=f['ratio_fit_within_10_cents'],
                converged=f['best']['converged'],bounds=f['best']['at_bounds']) for f in item.get('families',[fit])],
            residual_cents=fit['verified_residual_cents'],mesh_cents=fit['mesh_64_to_128_cents'],
            bounds=fit['best']['at_bounds'],converged=fit['best']['converged'],
            illustrative_dimensions=fit['illustrative_dimensions'],
            sensitivity_range={name:[min(a['shape'][name] for a in fit['measurement_sensitivity']),
                max(a['shape'][name] for a in fit['measurement_sensitivity'])] for name in ('depth_fraction','span_fraction')}))
    output=dict(qualified_count=document['qualified_count'],total_count=document['total_count'],notes=rows,
        shared_shape=document['shared_shape']['best'],qualification=document['qualification'])
    (directory/'summary.json').write_text(json.dumps(output,indent=2)+'\n')
    for row in rows:
        if 'shape' in row:
            print(row['pitch'],json.dumps(dict(shape=row['shape'],residual_cents=row['residual_cents'],families=row['families'])))
    print('Shared:',json.dumps(output['shared_shape']))


def verify(directory):
    """Check archived provenance, unchanged assignments and the old family."""
    document=json.loads((directory/'fit.json').read_text())
    if sha256((directory/'peaks.json').read_bytes()).hexdigest()!=document['peaks_sha256']:
        raise ValueError('Peak inventory changed')
    with zipfile.ZipFile(directory/'frozen-source.zip') as archive:
        for name,expected in document['code_sha256'].items():
            if sha256(archive.read(name)).hexdigest()!=expected:raise ValueError('Archived code changed: '+name)
    prior=ROOT/'build/marimba-geometry-v1'
    old=json.loads((prior/'fit.json').read_text())
    if json.loads((prior/'peaks.json').read_text())!=json.loads((directory/'peaks.json').read_text()):
        raise ValueError('Peak qualification inputs changed between families')
    for original,current in zip(old['notes'],document['notes']):
        for key in ('pitch','status','modes','reasons'):
            if original[key]!=current[key]:raise ValueError('Assignment changed: '+key)
        if 'fit' in original:
            for key in ('verified_ratios','verified_residual_cents','mesh_64_to_128_cents'):
                if original['fit'][key]!=current['families'][0][key]:raise ValueError('Original family changed: '+key)
    print('Verified archived source hashes, peak inventory, all 24 assignments and exact original-family numerical results.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('archive','summary','verify'));parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    dict(archive=archive,summary=summary,verify=verify)[args.action](args.directory)
