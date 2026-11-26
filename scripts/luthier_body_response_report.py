"""Audited percentile-first sidecar for a completed reduced-response experiment."""
import argparse
from pathlib import Path
import numpy as np
from scripts import luthier_body_response_study as study
from scripts.urmp_phrase_study import save,digest


def report(parent,out):
    study.audit(parent)
    if out.exists():raise ValueError('Use a new report directory')
    data=study.source.read(parent/'evaluation.json');original=study.source.read(parent/'report.json')
    names=('baseline','gain_only','rich');summary={};rows=[]
    for name in names:
        errors=[];ratios=[];counts=[]
        for i,row in enumerate(data[name]['notes']):
            p=row['percentile'];base=data['baseline']['notes'][i]['percentile']
            if p['schemaId']!=base['schemaId']:raise ValueError('Candidate changed reference partition')
            rp=p['reference']['totalPower'];errors.append(sum(b['squaredDiscrepancy'] for b in p['bands'])/rp)
            ratios.append(p['predictedToReferencePower']);counts.append(p['schema']['effectiveBands'])
        summary[name]=dict(percentileMagnitudeError=100*np.sqrt(float(np.mean(errors))),powerRatio=float(np.mean(ratios)),effectiveBandCounts=counts,**original['scores'][name])
    for i,row in enumerate(data['rich']['notes']):
        ref=data['baseline']['notes'][i]['percentile'];rich=row['percentile'];edges=ref['schema']['frequencyEdgesHz'];rp=ref['reference']['totalPower']
        for k,(a,b) in enumerate(zip(ref['bands'],rich['bands'])):
            rows.append(dict(noteId=row['noteId'],lowHz=edges[k],highHz=edges[k+1],referenceShare=a['referencePower']/rp,
                baselineDiscrepancy=a['squaredDiscrepancy']/rp,richDiscrepancy=b['squaredDiscrepancy']/rp,
                delta=(b['squaredDiscrepancy']-a['squaredDiscrepancy'])/rp))
    out.mkdir(parents=True)
    save(out/'report.json',dict(parent=str(parent.resolve()),parentCompleteHash=digest(parent/'complete.json'),summary=summary,
        primary='100sqrt(equal-note mean(sum reference-percentile within-band squared magnitude discrepancy / total reference power)). Level-sensitive; includes DC-Nyquist and model-only energy. Underlying shared analyzer uses centered padded demeaned 2048/240 windows; distinct from full-contained-window fitting loss.',
        diagnostics='Fine-spectrum score is 100sqrt(equal-note squared Hellinger). Harmonic-motion RMSE is dimensionless time-centered H1-12 amplitude share, available for only three notes; finite resolution, not pressure or vibrato-law identification.',
        improvedNotes=sum(b['loss']<a['loss'] for a,b in zip(data['baseline']['notes'],data['rich']['notes'])),
        largestImprovements=sorted(rows,key=lambda r:r['delta'])[:10],largestRegressions=sorted(rows,key=lambda r:r['delta'],reverse=True)[:10],allBandChanges=rows,
        limits=original['limits']))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained');labels=['Existing','Body gain','Richer response'];colors=['#666666','#537ea0','#b15f36']
    axes[0].bar(labels,[summary[n]['percentileMagnitudeError'] for n in names],color=colors)
    axes[0].set(title='Reference-percentile magnitude error',ylabel='Error relative to reference (%)')
    axes[1].bar(labels,[summary[n]['score'] for n in names],color=colors)
    axes[1].set(title='Full-spectrum normalized shape error',ylabel='100 × Hellinger distance')
    fig.suptitle('Ten excluded notes · same frozen performance controls · lower is better')
    fig.savefig(out/'percentile-comparison.png',dpi=160);plt.close(fig)
    print(study.json.dumps(summary,indent=2))


def main(arguments=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent',type=Path);p.add_argument('out',type=Path);a=p.parse_args(arguments);report(a.parent,a.out)
