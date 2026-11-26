"""Separate mesh changes from reduction changes using sealed numerical studies."""
import argparse
from pathlib import Path
import numpy as np
from scripts import luthier_source_inference_study as prior
from scripts import luthier_dimensions_study as dimensions
from scripts.urmp_phrase_study import save,digest
from scripts.luthier_numerical_fixes_study import protocol,intervals,HZ


def run(parent,out):
    if out.exists():raise ValueError('Preserve sidecars; choose a new directory')
    p=protocol(parent,False);prior.verify(parent);old=Path(p['parent']);prior.verify(old)
    out.mkdir(parents=True);code=prior.archive(out)
    save(out/'protocol.json',dict(version='mesh-versus-reduction-attribution-v1',
        inputs={str(x.resolve()):digest(x) for x in (parent/'complete.json',parent/'protocol.json',old/'complete.json',old/'protocol.json')},
        code=code,archiveHash=digest(out/'source.zip'),
        method='Compare old45snapshot and new144eigen-plus-static reductions atidenticalmeshes,coefficients,16patches and4receivers. Exactcommonfrequency subset; same metricweights forboth. No refit or candidate selection.',
        qualification='New144is a better-checked comparator, not exact truth everywhere. IndependentfullFEcheckpoints and96to144convergence remain separate. Small oldmesherror can reflect cancellation of reductionerrors; largeoldmesherror can include reductioncontamination. Mode/area correlations do not uniquelyidentify causes.'))
    groups={}
    for case in p['cases']:groups.setdefault(tuple(case['geometry'].values()),[]).append(case['name'])
    oldhz=np.arange(30.,3600.1,2.);hz=np.intersect1d(HZ,oldhz);oi=np.searchsorted(oldhz,hz);ni=np.searchsorted(HZ,hz);results={}
    full=dimensions.read(parent/'results.json')
    for names in groups.values():
        folder='-'.join(names)
        with np.load(old/folder/'responses.npz') as a,np.load(parent/folder/'responses.npz') as b:
            for name in names:
                case=next(c for c in p['cases'] if c['name']==name);damping=case['body']['damping']
                older=[a[f'{name}-{i}-targeted7-16'][:,oi] for i in range(3)]
                newer=[b[f'{name}-{i}-damping-{damping}'][:,ni] for i in range(4)]
                results[name]=dict(withinMeshOldVsEnriched=[intervals(x,y,hz) for x,y in zip(older,newer)],
                    originalMeshSteps=[intervals(older[i],older[i+1],hz) for i in range(2)],
                    enrichedMeshSteps=[intervals(newer[i],newer[i+1],hz) for i in range(3)])
    save(out/'results.json',results)
    meshSummary={}
    for name,item in full['meshes'].items():
        areas=[m['removedAreaM2'] for m in item['meshes']]
        meshSummary[name]=dict(removedAreasM2=areas,relativeAreaSteps=[areas[i+1]/areas[i]-1 for i in range(3)],
            matchedModeSteps=[dict(minimumMac=min(x['mac'] for x in c['assignments']),maximumMatchedFrequencyShift=max(abs(x['relativeFrequencyShift']) for x in c['assignments']),
                minimumClusterCosine=min(x['minimumSubspaceCosine'] for x in c['clusters'])) for c in item['correspondence']])
    save(out/'mesh-summary.json',meshSummary)
    summary={name:dict(lowBandOldMeshPercent=[100*max(r['relativeL2'] for r in step['30-900']) for step in item['originalMeshSteps']],
        lowBandEnrichedMeshPercent=[100*max(r['relativeL2'] for r in step['30-900']) for step in item['enrichedMeshSteps']],
        lowBandWithinMeshPercent=[100*max(r['relativeL2'] for r in step['30-900']) for step in item['withinMeshOldVsEnriched']]) for name,item in results.items()}
    save(out/'summary.json',summary)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(11,8))
    for ax,(name,item) in zip(axes.flat,summary.items()):
        ax.plot([1,2],item['lowBandOldMeshPercent'],'o-',label='Original 45-state reduction')
        ax.plot([1,2,3],item['lowBandEnrichedMeshPercent'],'o-',label='Enriched spectral reduction')
        ax.set_xticks([1,2,3],['1.8→1.35','1.35→1.0','1.0→0.8']);ax.set_title(name);ax.set_xlabel('Mesh spacing change (mm)');ax.set_ylabel('30–900 Hz worst-receiver error (%)');ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(out/'mesh-attribution.png',dpi=150);plt.close(fig)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Luthier mesh versus reduction</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px}img{width:100%}</style><h1>Mesh changes versus reduction changes</h1><p>Identical physical coefficients, radiation, receivers and common frequency samples. The richer reduction changes the numerical representation, not the physical model. A coarse-reduction mesh comparison can include reduction error as well as mesh error.</p><img src="mesh-attribution.png"><p><a href="results.json">All intervals and receivers</a> · <a href="mesh-summary.json">Cut areas and mode correspondence</a> · <a href="protocol.json">Protocol</a></p><p>Correlated area or mode changes do not establish unique causation. Finite direct checks do not prove exactness everywhere.</p>')
    prior.finish(out);print(summary,flush=True)


def audit(out):
    prior.verify(out);p=dimensions.read(out/'protocol.json')
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Input changed')
    print('Audit passed',out)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('run');p.add_argument('parent',type=Path);p.add_argument('output',type=Path)
    sub.add_parser('audit').add_argument('output',type=Path);a=parser.parse_args(argv)
    if a.command=='run':run(a.parent,a.output)
    else:audit(a.output)

if __name__=='__main__':main()
