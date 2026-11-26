"""Audited result summaries and plots for the three-stage Luthier experiment."""
import argparse
from pathlib import Path
import json
import numpy as np
from scripts.luthier_experiments import audit,read,average,source
from scripts.urmp_phrase_study import save,digest

def texture_shapes(result):
    groups={}
    for item in result['diagnostics']:
        s=item['diagnostics']['staticEnergy']
        if s['status']!='ok':continue
        r=s['reference']['totalPower'];q=s['predicted']['totalPower'];error=sum(b['squaredDiscrepancy'] for b in s['bands'])
        # Recover the full-bin magnitude inner product; no band-total approximation.
        loss=max(0.,1.-(r+q-error)/(2*np.sqrt(r*q)))
        groups.setdefault(item['stratum'],[]).append(loss)
    return dict(equalStratumHellinger=100*float(np.sqrt(np.mean([np.mean(v) for v in groups.values()]))),strata={k:dict(n=len(v),hellinger=100*float(np.sqrt(np.mean(v)))) for k,v in groups.items()})


def run(parent,out):
    if out.exists():raise ValueError('Use a new reporting directory')
    audit(parent);out.mkdir(parents=True)
    summary=read(parent/'summary.json');protocol=read(parent/'protocol.json')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    families=('violin','viola','cello');fig,axes=plt.subplots(1,3,figsize=(15,5),constrained_layout=True)
    configs=(('Localized correction: TinySOL','Median harmonic-share error (0–100)',('baseline','broad','local')),
             ('Dynamic refinement: TinySOL','Median fine-spectrum Hellinger (0–100)',('incumbent','selected')),
             ('Event texture: URMP','Conditional texture loss (lower is better)',('neutral','selected','constant-proxy','mean-cycle')))
    colors=('#aab2bf','#334e75','#527d79','#bd8e57')
    for panel,(title,ylabel,arms) in enumerate(configs):
        ax=axes[panel];x=np.arange(3);width=.8/len(arms)
        for i,arm in enumerate(arms):
            values=[]
            for fam in families:
                s=summary['results'][fam]
                values.append(s['local']['tinysol'][arm]['medianHarmonic'] if panel==0 else s['dynamic'][arm]['medianFine'] if panel==1 else s['texture'][arm]['loss'])
            ax.bar(x-.4+width*(i+.5),values,width,label=arm,color=colors[i])
        ax.set_xticks(x,families);ax.set_xlabel('Instrument');ax.set_ylabel(ylabel);ax.set_title(title);ax.legend(fontsize=8);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Luthier: performance-conditioned nontraining comparisons',fontsize=15)
    fig.savefig(out/'comparison.png',dpi=160);plt.close(fig)
    local=read(parent/'local/evaluation.json');dynamic=read(parent/'dynamic/evaluation.json');texture=read(parent/'texture/evaluation.json');details={}
    for fam in families:
        lf=read(parent/'local/frozen.json')[fam];df=read(parent/'dynamic/frozen.json')[fam]
        tr=next(x for x in texture if x['family']==fam);training=read(parent/'texture'/f'{fam}-training.json')
        best_by_mechanism={}
        for label,predicate in (
            ('neutral',lambda r:r['color']==0 and r['clone_gain']==0),
            ('color-only',lambda r:r['color']!=0 and r['clone_gain']==0),
            ('pulse-only',lambda r:r['color']==0 and r['clone_gain']>0),
            ('combined',lambda r:r['color']!=0 and r['clone_gain']>0)):
            eligible=[v for v in training if predicate(v['response']) and v['guard']]
            best_by_mechanism[label]=min(eligible,key=lambda v:v['summary']['loss']) if eligible else None
        rr=[x for x in local if x['family']==fam and x['clean']]
        details[fam]=dict(localSelections={src:v['model']['research'] for src,v in lf.items()},
            localMedianPowerRatio={arm:float(np.median([x['arms'][arm]['wavePower']/x['arms']['baseline']['wavePower'] for x in rr])) for arm in ('broad','local')},
            localBoundary='All selected floor/mix values are grid endpoints; not continuous optima.',
            dynamicSelected={d:dict(rolloff=v['rolloff'],damping=v['damping'],response=v['response'],research=v['research']) for d,v in df['models'].items()},
            dynamicTraining=dict(incumbent=df['baseline'],selected=df['training']),dynamicValidation=dynamic['contrasts'][fam],
            textureSelected=tr['selected'],textureTrainingMechanisms=best_by_mechanism,
            textureValidation={arm:dict(loss=v['summary']['loss'],strata=v['summary']['strata'],harmonicError=v['summary']['harmonic_error'],lowBiteMaxPowerRatio=v['summary']['low_bite_max_power_ratio'],relativeWavePower=v['power']/tr['results']['neutral']['power'],normalizedFineShape=texture_shapes(v)) for arm,v in tr['results'].items()},
            proxyRms=dict(event=tr['eventGateRms'],constant=tr['constantGateRms']))
    corpus=read(Path(read(Path(protocol['parent'])/'protocol.json')['parent'])/'samples.json')['rows'];bykey={r['key']:r for r in corpus};weighted={}
    for fam in families:
        weighted[fam]=dict(local={},dynamic={})
        for src in ('iowa','tinysol'):
            selected=[row for row in local if row['family']==fam and row['source']==src and row['clean']];rr=[bykey[row['key']] for row in selected]
            weighted[fam]['local'][src]={arm:source.score(rr,{row['key']:row['arms'][arm] for row in selected}) for arm in ('baseline','broad','local')}
        selected=[row for row in dynamic['rows'] if row['family']==fam];rr=[bykey[row['key']] for row in selected]
        weighted[fam]['dynamic']={arm:100*float(np.sqrt(average(rr,{row['key']:row['arms'][arm] for row in selected},'fineLoss'))) for arm in ('incumbent','selected')}
    output=dict(summary=summary,weightedEvaluation=weighted,details=details,inputs={str(parent.resolve()/'complete.json'):digest(parent/'complete.json')},
        reportCodeSha256=digest(Path(__file__)),scope='Previously examined nontraining material; medians for isolated-note plots, existing conditional objective for texture. Panels have different metrics and cannot be compared numerically.',limits=protocol['limits'])
    save(out/'report.json',output);save(out/'complete.json',{p.name:digest(p) for p in out.iterdir() if p.is_file()})
    print(json.dumps(output,indent=2))

def main(arguments=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent',type=Path);p.add_argument('output',type=Path);a=p.parse_args(arguments);run(a.parent,a.output)
if __name__=='__main__':main()
