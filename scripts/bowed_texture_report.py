"""Summarize an immutable independent-contact study without selecting new models."""
import argparse
import json
from pathlib import Path
import numpy as np
from scripts.bowed_texture_study import audit, guarded
from scripts.urmp_phrase_study import save


def report(source,output):
    audit(source)
    output.mkdir(parents=True,exist_ok=False)
    raw=json.loads((source/'report.json').read_text());frozen=json.loads((source/'frozen.json').read_text());rows=[]
    for track in raw['tracks']:
        family=track['family'];baseline=track['results']['tagged']['validation']
        for arm,result in track['results'].items():
            detail=json.loads((source/family/(arm+'-diagnostics.json')).read_text())['objective_rows']
            terms={}
            for term in ('band','off','envelope','intermittency'):
                groups={}
                for item in detail:
                    if term in item['terms']:groups.setdefault(item['stratum'],[]).append(item['terms'][term])
                terms[term]=float(np.mean([np.mean(values) for values in groups.values()])) if groups else None
            seeds=result.get('seed_results',[dict(seed=337,validation=result['validation'])])
            checks=[dict(seed=s['seed'],loss=s['validation']['loss'],guard_passed=guarded(s['validation'],baseline)) for s in seeds]
            row=dict(family=family,arm=arm,terms=terms,seeds=checks,support=track['support']['validation'])
            if arm in frozen['models'][family]:
                row['texture']=frozen['models'][family][arm]['texture']
                row['training_guard_passed']=frozen['fits'][family][arm]['selected_training']['guard_passed']
            rows.append(row)
            print(family,arm,'terms',terms,'seeds',checks,flush=True)
    save(output/'analysis.json',dict(rows=rows,scope='Descriptive comparison only; no validation selection or shared parent.',
        low_bite_guard_units='Maximum low-bite predicted/reference mean-square envelope-power ratio; 2 means +3.01 dB.'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,3,figsize=(12,4),sharey=False)
    names=['gaussian','impulses','fixed-mixture'];colors=['#3a6b9a','#b37732','#6c558e']
    for ax,track in zip(axes,raw['tracks']):
        family=track['family'];base=track['results']['tagged']['validation']['loss']
        for i,(arm,color) in enumerate(zip(names,colors)):
            r=next(r for r in rows if r['family']==family and r['arm']==arm)
            ax.scatter(np.full(len(r['seeds']),i)+np.linspace(-.08,.08,len(r['seeds'])),[s['loss'] for s in r['seeds']],color=color,s=40)
        ax.axhline(base,color='gray',linestyle='--',label='Tagged incumbent')
        support=track['support']['validation']
        ax.set_title(f"{family.title()}: {len(support['note_ids'])} notes, {support['unique_observation_seconds']:.2f}s")
        ax.set_xticks(range(3),['Gaussian','Impulses','Mixture']);ax.set_ylabel('Conditional texture loss (lower is better)');ax.grid(axis='y',alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('Independent per-recording contact fits — three fixed evaluation seeds\nPreviously examined recordings; target-derived gestures; no hierarchy or promotion',fontsize=11)
    fig.tight_layout();fig.savefig(output/'validation.png',dpi=170);plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True);r=s.add_parser('report');r.add_argument('source',type=Path);r.add_argument('output',type=Path);a=p.parse_args();report(a.source,a.output)
