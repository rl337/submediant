"""Archive exact frozen study code or summarize completed marimba evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zipfile
import math

ROOT=Path(__file__).resolve().parents[1]


def run(action,directory):
    freeze=json.loads((directory/'fit.freeze.json').read_text())
    if action=='archive':
        files=dict(freeze['code'])
        files['docs/inspiration/marimba-transfer-v1.protocol.json']=freeze['protocol_sha256']
        payloads={name:(ROOT/name).read_bytes() for name in files}
        if any(sha256(payloads[name]).hexdigest()!=expected for name,expected in files.items()):
            raise ValueError('Current code differs from freeze; refusing to archive')
        with zipfile.ZipFile(directory/'frozen-source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
            for name,payload in payloads.items():archive.writestr(name,payload)
        print('Archived '+str(len(files))+' exact source/protocol files')
    else:
        evaluation=json.loads((directory/'evaluation.json').read_text())
        result=dict(freeze_sha256=freeze['freeze_sha256'],status=evaluation['status'],selected=freeze['fit']['selected'],
                    sources=freeze['sources'],limitations=freeze['protocol']['gaps'],candidates={})
        for name,item in freeze['fit']['candidates'].items():
            metrics=evaluation.get('candidates',{}).get(name)
            rows=metrics['rows'] if metrics else []
            mean=lambda key:sum(row[key] for row in rows)/len(rows) if rows else None
            result['candidates'][name]=dict(profile=item['profile'],converged=item['converged'],nfev=item['nfev'],
                training_loss=item['training_loss'],validation_loss=item['validation']['mean_loss'],
                test_loss=metrics['mean_loss'] if metrics else None,
                test_absolute_l1_pp=mean('absolute_l1_pp'),test_relative_l1_pp=mean('relative_l1_pp'),
                test_mean_rms_error_db=mean('rms_error_db'),
                bounds=item['bounds'])
            if rows:
                groups={}
                for key in ('temporal','absolute','relative'):
                    groups[key]=sum(.25*sum((math.log10(max(a,1e-6))-math.log10(max(b,1e-6)))**2
                        for a,b in zip(row['predicted'][key],row['reference'][key]))/len(row['predicted'][key])
                        for row in rows)/len(rows)
                groups['rms']=sum(.25*(row['rms_error_db']/6)**2 for row in rows)/len(rows)
                result['candidates'][name]['test_loss_groups']=groups
        if evaluation.get('candidates'):
            quality={row['pitch']:row for row in evaluation['source']['quality']}
            result['per_pitch']=[]
            uniform=evaluation['candidates']['uniform-beam']['rows']
            tuned=evaluation['candidates']['tuned-marimba']['rows']
            for a,b in zip(uniform,tuned):
                pitch=a['pitch']
                if pitch!=b['pitch']:raise ValueError('Paired pitches differ')
                tuning=freeze['fit']['training_tuning_cents']
                predicted=440*2**((pitch-69)/12)*2**(tuning/1200)
                result['per_pitch'].append(dict(pitch=pitch,uniform_loss=a['loss'],tuned_loss=b['loss'],
                    tuned_minus_uniform=b['loss']-a['loss'],predicted_f0_hz=predicted,
                    measured_f0_hz=quality[pitch]['f0_hz'],
                    predicted_pitch_error_cents=1200*math.log2(predicted/quality[pitch]['f0_hz'])))
            result['tuned_wins']=sum(row['tuned_minus_uniform']<0 for row in result['per_pitch'])
            result['pitch_diagnostic']='Derived after evaluation from frozen tuning and independently measured source f0; not used to refit or select.'
        path=directory/'summary.json'
        path.write_text(json.dumps(result,indent=2)+'\n');print(path.read_text())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('archive','summary'))
    parser.add_argument('directory',type=Path)
    args=parser.parse_args();run(args.action,args.directory)
