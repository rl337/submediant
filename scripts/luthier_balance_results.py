"""Percentile-first visual report for a sealed spectral-balance experiment."""
import argparse
import os
from pathlib import Path
import numpy as np
from scripts import luthier_spectral_balance_study as study
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save,digest


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('study',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args(argv)
    parent=args.study.resolve();out=args.output.resolve()
    if out.exists():raise ValueError('Preserve existing reports')
    p=study.protocol(parent,False);archive.verify(parent);out.mkdir(parents=True)
    rows=study.read(parent/'diagnostics.json');summary=study.read(parent/'summary.json');patterns=study.read(parent/'patterns.json');example=p['auditions'][0]
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(15,10),layout='constrained')
    for i,source in enumerate(study.SOURCES):
        r=next(r for r in rows if r['pair']==example and r['source']==source);arms=r['arms'];ref=arms['baseline']['calibrated']['percentiles']
        edges=ref['schema']['frequencyEdgesHz'];n=ref['schema']['effectiveBands'];x=np.arange(n);labels=[f'{a:.0f}–{b:.0f}' for a,b in zip(edges[:-1],edges[1:])]
        plots=[('reference',-.3,'#777777'),('baseline',-.1,'#d28a2d'),('balance',.1,'#306fa5'),('native',.3,'#37804e')]
        for arm,shift,color in plots:
            quantile=ref if arm=='reference' else arms[arm]['calibrated']['percentiles']
            if quantile['schemaId']!=ref['schemaId']:raise ValueError('Changed reference percentile schema')
            shares=quantile['reference' if arm=='reference' else 'predicted']['shares'];axes[i,0].bar(x+shift,np.array(shares)*100,.2,label=arm,color=color)
            if arm!='reference':
                errors=np.array([v['squaredDiscrepancy'] for v in quantile['bands']])/quantile['reference']['totalPower'];axes[i,1].bar(x+shift,errors*100,.2,label=arm,color=color)
        axes[i,0].set(title=source+': energy distribution',ylabel='Share of full-spectrum energy (%)')
        axes[i,1].set(title=source+': full-domain discrepancy',ylabel='Squared magnitude discrepancy / reference power (%)')
        for ax in axes[i]:ax.set_xticks(x,labels,rotation=50,ha='right');ax.set_xlabel('Reference percentile band frequency range (Hz)');ax.legend(fontsize=8)
    fig.suptitle('Predeclared G3 example: fixed bodies, reference-defined bands; mean powers across four receivers',fontsize=13)
    fig.savefig(out/'percentile-comparison.png',dpi=150);plt.close(fig)
    counts={s:{str(h):sum(r['source']==s and round(r['excessPeakHarmonic'])==h for r in patterns) for h in (1,2,3)} for s in study.SOURCES}
    link=os.path.relpath(parent,out)
    body='<!doctype html><meta charset="utf-8"><title>Luthier balance results</title><style>body{font:16px system-ui;max-width:1200px;margin:30px auto;padding:20px;line-height:1.5}img,audio{width:100%}</style><h1>What moving spectral energy changed</h1><p>Across54source/note observations,53largest normalized excess peaks fall nearH1orH2. The excess is not confined to one fixed frequency; this does not uniquely identify excitation versus body causation.</p><img src="percentile-comparison.png"><p>These bands cover DC through Nyquist; unresolved percentile targets merge. Per-source training recording gains are fixed. Diagnostic balance additionally preserves each baseline clip’s energy with one scalar across four receivers; that scalar is not a physical instrument parameter.</p>'
    for source in study.SOURCES:
        body+=f'<h2>{source}</h2>'
        for role in ('development','evaluation'):
            d=summary[source][role];body+=f'<p>{role} harmonic-envelope distance: baseline {d["baseline"]["harmonicPercent"]:.2f}; balance {d["balance"]["harmonicPercent"]:.2f}; texture {d["texture"]["harmonicPercent"]:.2f}; both {d["both"]["harmonicPercent"]:.2f}; native excitation {d["native"]["harmonicPercent"]:.2f}.</p>'
        d=summary[source]['evaluation'];body+=f'<p>Evaluation fine-spectrum shape: baseline {d["baseline"]["fineShapePercent"]:.2f}; balance {d["balance"]["fineShapePercent"]:.2f}; texture {d["texture"]["fineShapePercent"]:.2f}; native {d["native"]["fineShapePercent"]:.2f}. Lower is better; these differ from the harmonic objective.</p>'
        body+=f'<p>Each note: reference → baseline → balance → texture challenger → both → native excitation. Three predeclared notes, one common display gain:</p><audio controls src="{link}/auditions/{source}-factorial.wav"></audio>'
    body+=f'<p><a href="{link}/report.html">Training surfaces, coordinate maps and protocol</a> · <a href="{link}/diagnostics.json">All percentile, missing/excess and temporal reports</a> · <a href="{link}/report-recovery.json">Report-only failure recovery and independent waveform verification</a></p><p>Conclusion: modest TinySOL balance gains do not establish a shared fix. Iowa evaluation worsens under the tested correction. Simple sinusoidal fast AM barely helps the harmonic metric and worsens fine-spectrum error. Native source damping reductions have mixed results. No accepted instrument changed. The correction emphasizes reference-dominant bins; this does not rule out other spectral-balance interventions.</p>'
    (out/'report.html').write_text(body)
    save(out/'provenance.json',dict(parent=str(parent),parentCompletion=digest(parent/'complete.json'),scriptHash=digest(Path(__file__)),countsByNearestHarmonic=counts,examplePair=example,scope='Report-only; no reselection'))
    archive.finish(out);print(out/'report.html')

if __name__=='__main__':main()
