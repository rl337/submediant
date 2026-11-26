"""Visualize frozen source-response tests without changing candidate selection."""
import argparse,json
from pathlib import Path
import numpy as np
from scripts.bowed_source_response_study import audit
from scripts.urmp_phrase_study import save,digest

def run(study,out):
    audit(study)
    if out.exists():raise ValueError('Preserve reports')
    out.mkdir(parents=True);evaluation=json.loads((study/'evaluation.json').read_text());dynamic=json.loads((study/'dynamics.json').read_text())['rows'];training=json.loads((study/'training.json').read_text());frozen=json.loads((study/'frozen.json').read_text())
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    families=('violin','viola','cello');x=np.arange(3);fig,axes=plt.subplots(1,2,figsize=(13,5),constrained_layout=True)
    for j,arm in enumerate(('baseline','sourceOnly','joint')):
        values=[next(r['score'] for r in evaluation['summary'] if r['family']==f and r['target']==r['donor']=='tinysol' and not r['processed'] and r['arm']==arm) for f in families]
        axes[0].bar(x+(j-1)*.25,values,.25,label={'baseline':'Existing','sourceOnly':'Coupling only','joint':'Coupling + dynamics'}[arm])
    for j,arm in enumerate(('reference','baseline','dynamicOnly','joint')):
        values=[next(r['referenceDeltaPoints'] if arm=='reference' else r['modelDeltaPoints'] for r in dynamic if r['family']==f and r['arm']==('baseline' if arm=='reference' else arm)) for f in families]
        axes[1].bar(x+(j-1.5)*.2,values,.2,label={'reference':'Recording','baseline':'Existing','dynamicOnly':'Dynamics only','joint':'Joint'}[arm])
    axes[0].set(title='Nontraining TinySOL spectral score',ylabel='RMS harmonic-share Hellinger score (0–100; lower better)')
    axes[1].set(title='Soft-to-loud upper-harmonic change',ylabel='Median increase above 4.5 × F0 (percentage points)')
    for ax in axes:ax.set_xticks(x,families);ax.legend(fontsize=9);ax.grid(axis='y',alpha=.2)
    fig.suptitle('Independent source-conditioned selections; previously examined pitch groups\n231 selection clips, 436 nontraining clips; body fixed')
    fig.savefig(out/'outcomes.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(14,4),constrained_layout=True)
    for ax,family in zip(axes,families):
        values=np.array([training['results'][family]['tinysol'][str(i)]['score'] for i in range(20)]).reshape(4,5)
        im=ax.imshow(values,origin='lower',aspect='auto',cmap='viridis');ax.set_xticks(range(5),[0,.5,1,1.5,2]);ax.set_yticks(range(4),[0,.25,.5,1]);ax.set(xlabel='Dynamic slope',ylabel='Coupling mix',title=family+' selection score');fig.colorbar(im,ax=ax)
        for i in range(4):
            for j in range(5):ax.text(j,i,f'{values[i,j]:.2f}',ha='center',va='center',fontsize=8,color='white' if values[i,j]<values.mean() else 'black')
    fig.savefig(out/'factorial.png',dpi=150);plt.close(fig)
    # Same observed harmonic support for all candidate comparisons, excluding weak targets.
    notch=[]
    for r in evaluation['rows']:
        family=r['family'];selected=frozen['selections'][family]['tinysol']['sourceOnly']['cell']
        for h in ([8,9] if family=='violin' else [8] if family=='viola' else [9]):
            before=[];after=[]
            for key,base in r['cells']['0'].items():
                ref=base['referenceHarmonicShares'][h-1]
                if ref<.001:continue
                new=r['cells'][str(selected)][key]
                before.append(10*np.log10(max(base['harmonicShares'][h-1],1e-12)/ref));after.append(10*np.log10(max(new['harmonicShares'][h-1],1e-12)/ref))
            notch.append(dict(family=family,harmonic=h,qualifiedClips=len(before),baselineMedianDb=float(np.median(before)),sourceOnlyMedianDb=float(np.median(after))))
    save(out/'summary.json',dict(parent_complete_sha256=digest(study/'complete.json'),script_sha256=digest(Path(__file__)),primary=[r for r in evaluation['summary'] if r['donor']==r['target'] and not r['processed']],dynamics=dynamic,notches=notch,
        trainingRenders=training['renders'],evaluationRenders=evaluation['renders']))
    save(out/'complete.json',{str(p.relative_to(out)):digest(p) for p in sorted(out.iterdir()) if p.is_file()});print(json.dumps(notch,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.study,a.output)
