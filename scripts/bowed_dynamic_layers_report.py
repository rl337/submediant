"""Summarize completed independent dynamic fits without changing selections."""
import argparse
from pathlib import Path
import numpy as np
from scripts.bowed_dynamic_layers_study import audit,read,save,digest

def run(study,out):
    audit(study)
    if out.exists():raise ValueError('Preserve reports')
    out.mkdir();p=read(study/'protocol.json');frozen=read(study/'frozen.json');evaluation=read(study/'evaluation.json');training=read(study/'training.json')
    for fam,arms in frozen['selections'].items():
        for dynamic in ('pp','mf','ff'):
            scores=training['families'][fam]['scores'][dynamic]
            assert scores[arms[dynamic]['cell']]<=scores[arms['pooled']['cell']]+1e-12
    (out/'models').mkdir()
    for fam,arms in frozen['selections'].items():
        for arm,choice in arms.items():save(out/'models'/f'{fam}-{arm}.json',choice['model'])
    rows=[]
    for fam,arms in frozen['selections'].items():
        models=p['candidates'][fam]
        for arm,choice in arms.items():
            m=choice['model'];values=dict(rolloff=m['rolloff'],damping=m['damping'],coupling=m['response']['coupling_mix'])
            domains={name:sorted({mm['response']['coupling_mix'] if name=='coupling' else mm[name] for mm in models}) for name in values}
            profiles={name:[dict(value=value,bestScore=min(s for s,mm in zip(training['families'][fam]['scores'][arm],models) if (mm['response']['coupling_mix'] if name=='coupling' else mm[name])==value)) for value in domains[name]] for name in values}
            rows.append(dict(family=fam,arm=arm,parameters=values,gridEdge={k:values[k] in (v[0],v[-1]) for k,v in domains.items()},nearBestCount=len(choice['nearBest']),nearBestRanges={k:[min(n[k] for n in choice['nearBest']),max(n[k] for n in choice['nearBest'])] for k in values},profiles=profiles,trainingScore=choice['score']))
    save(out/'summary.json',dict(parameters=rows,evaluation=evaluation['summary'],contrasts=[{k:v for k,v in c.items() if k!='rows'} for c in evaluation['contrasts']],studyHash=digest(study/'complete.json')))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fams=('violin','viola','cello');fig,axes=plt.subplots(1,3,figsize=(13,4),constrained_layout=True)
    for ax,fam in zip(axes,fams):
        for arm in ('baseline','pooled','independent'):
            values=[next(s['score'] for s in evaluation['summary'] if s['family']==fam and s['arm']==arm and s['dynamic']==d) for d in ('pp','mf','ff')]
            ax.plot(('pp','mf','ff'),values,'o-',label=arm)
        ax.set(title=fam,ylabel='Spectral distance (lower better)');ax.legend();ax.grid(alpha=.2)
    fig.suptitle('Previously examined nontraining pitches; TinySOL unprocessed matched groups')
    fig.savefig(out/'scores.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(13,4),constrained_layout=True)
    for ax,name in zip(axes,('rolloff','damping','coupling')):
        for fam in fams:
            ax.plot(('pp','mf','ff'),[next(r['parameters'][name] for r in rows if r['family']==fam and r['arm']==d) for d in ('pp','mf','ff')],'o-',label=fam)
        ax.set(title=name);ax.legend();ax.grid(alpha=.2)
    fig.suptitle('Independent effective fits; connecting lines do not establish interpolation laws')
    fig.savefig(out/'parameters.png',dpi=150);plt.close(fig)
    save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in out.rglob('*') if f.is_file()})
    print('PARAMETERS',rows)
    print('EVALUATION',[s for s in evaluation['summary'] if s['dynamic']=='all'])
    print('CONTRAST',[{k:v for k,v in c.items() if k!='rows'} for c in evaluation['contrasts']])
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('study',type=Path);parser.add_argument('out',type=Path);a=parser.parse_args();run(a.study,a.out)
