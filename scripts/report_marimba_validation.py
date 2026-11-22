"""Verify frozen diagnostics and performance evidence without reopening fitting."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import zipfile
import wave


def digest(data):return sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def report(directory):
    frozen=json.loads((directory/'fit.json').read_text());expected=frozen.pop('freeze_sha256')
    if digest(frozen)!=expected:raise ValueError('Training freeze digest mismatch')
    with zipfile.ZipFile(directory/'source.zip') as archive:
        for name,value in frozen['registration']['code_sha256'].items():
            if sha256(archive.read(name)).hexdigest()!=value:raise ValueError('Training source archive mismatch')
    evaluation=json.loads((directory/'evaluation.json').read_text());fourth=json.loads((directory/'fourth-mode.json').read_text())
    if evaluation['freeze_sha256']!=expected or fourth['freeze_sha256']!=expected:raise ValueError('Evidence belongs to another fit')
    print('Training renders:',frozen['fit']['actual_training_render_calls'],'residual calls:',frozen['fit']['actual_residual_calls'])
    for name,item in evaluation['candidates'].items():
        model=json.loads((directory/(name+'-model.json')).read_text());identity=model.pop('identity')
        if identity!=digest(model) or identity!=item['model_identity']:raise ValueError('Model identity mismatch')
        summary={}
        for split in ('training','prediction'):
            rows=item[split]['rows'];n=len(rows)
            summary[split]=dict(loss=item[split]['mean_loss'],absolute_l1_pp=sum(r['absolute_l1_pp'] for r in rows)/n,
                relative_l1_pp=sum(r['relative_l1_pp'] for r in rows)/n,
                mean_abs_level_db=sum(abs(r['rms_error_db']) for r in rows)/n,
                mean_abs_late_db=sum(sum(abs(v) for v in r['late_error_db']) for r in rows)/(2*n))
        fit=frozen['fit']['candidates'][name]
        print(name,json.dumps(dict(metrics=summary,law=fit['law'],selection=fit['selection'],
            trials=[dict(converged=t.get('converged',False),at_bounds=t.get('at_bounds'),render_calls=t['render_calls']) for t in fit['trials']])))
    baseline=evaluation['candidates']['constant']['prediction']['mean_loss'];actual=evaluation['candidates']['register']['prediction']['mean_loss']
    print('Prediction improvement percent:',100*(1-actual/baseline))
    counts={}
    for row in fourth['notes']:
        for family in row['families']:counts[family['status']]=counts.get(family['status'],0)+1
    print('Fourth-mode outcomes:',json.dumps(counts))
    if (directory/'renders.json').exists():
        performance=json.loads((directory/'renders.json').read_text())
        with zipfile.ZipFile(directory/'performance-source.zip') as archive:
            for name,value in performance['code_sha256'].items():
                if sha256(archive.read(name)).hexdigest()!=value:raise ValueError('Performance source archive mismatch')
        for row in performance['renders']:
            path=directory/(row['model']+'-'+row['score']+'.wav')
            if sha256(path.read_bytes()).hexdigest()!=row['wav_sha256']:raise ValueError('Rendered WAV changed')
            if sha256((directory/(row['score']+'.json')).read_bytes()).hexdigest()!=row['score_sha256']:raise ValueError('Score changed')
            with wave.open(str(path),'rb') as audio:
                if audio.getnframes()!=row['frames'] or audio.getframerate()!=24000:raise ValueError('WAV frame clock mismatch')
            print('Render:',json.dumps(row))
    print('Verified training archive, frozen result, both model identities and available performance evidence.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    report(parser.parse_args().directory)
