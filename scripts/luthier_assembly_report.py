"""Audited report-only feature findings and observation-muting auditions."""
import zipfile
from pathlib import Path
from hashlib import sha256
import numpy as np
from scripts import luthier_assembly_study as study
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_body_assembly import BodyAssembler,AssemblyOptions


def report(parent,out):
    import soundfile as sf
    study.prior.audit(parent)
    if out.exists():raise ValueError('Preserve previous report')
    parent=parent.resolve();p=study.prior.protocol(parent,False);out.mkdir(parents=True)
    source=study.read(parent/'report.json');files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    reports={n:study.read(parent/(n+'-features.json')) for n in ('baseline','iir-default','aligned-default')}
    assembler=BodyAssembler(AssemblyOptions(**p['assembly']))
    hz=np.linspace(0,12000,12001);mismatch=abs(abs(assembler.transfer(hz,'iir'))-abs(assembler.transfer(hz,'aligned-fir')))
    rows={}
    for name,r in reports.items():
        errors=np.array(r['fullError']['squaredOverReference']);edges=r['schema']['frequencyEdgesHz']
        ranking=np.argsort(errors)[::-1]
        rows[name]=dict(wholePhraseError=r['fullErrorPercent'],bands=[dict(index=int(i),lowHz=edges[i],highHz=edges[i+1],
            shareOfSquaredError=float(errors[i]/errors.sum()),squaredErrorOverReference=float(errors[i]),
            missingOverReference=r['fullError']['missingOverReference'][i],excessOverReference=r['fullError']['excessOverReference'][i]) for i in ranking],
            removals={n:dict(errorAfterRemoval=f['removedErrorPercent'],deltaSquaredOverReference=f['totalRemovalDeltaSquaredOverReference']) for n,f in r['features'].items()})
    # These were registered diagnostics, not newly fitted or promoted candidates.
    clips={}
    for name in ('reference','baseline','iir-default','aligned-default'):
        y,rate=sf.read(parent/(name+'-full-phrase.wav'))
        if rate!=24000:raise ValueError('Unexpected audition rate')
        clips[name]=y[:6*rate]
    for name in ('legacy','aperture'):
        y,rate=sf.read(parent/('aligned-default-feature-'+name+'.wav'))
        if rate!=24000:raise ValueError('Unexpected feature rate')
        clips['without-'+name]=clips['aligned-default']-y[:6*rate]
    gains={n:1. if n=='reference' else source['listening']['common-gain']['gains']['aligned-default'] for n in clips}
    headroom=min(1.,.9/max(float(abs(y*gains[n]).max()) for n,y in clips.items()))
    order=['reference','aligned-default','without-legacy','without-aperture'];segments=[]
    for name in order:
        y=clips[name].copy()*gains[name]*headroom;y[-120:]*=np.linspace(1,0,120)
        segments.extend((y,np.zeros(12000)))
    sf.write(out/'common-gain-feature-removals.wav',np.concatenate(segments),24000,subtype='PCM_24')
    comparison=['reference','baseline','iir-default','aligned-default'];segments=[]
    for name in comparison:
        y=clips[name].copy()*gains[name]*headroom;y[-120:]*=np.linspace(1,0,120)
        segments.extend((y,np.zeros(12000)))
    sf.write(out/'common-gain-assembly-comparison.wav',np.concatenate(segments),24000,subtype='PCM_24')
    plot(out,reports)
    save(out/'report.json',dict(parent=str(parent),parentCompleteHash=digest(parent/'complete.json'),
        code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        wholePhraseFindings=rows,noteContainedScores=source['scores'],
        fullBandCrossoverMagnitudeMismatch=float(mismatch.max()),maximumMismatchFrequencyHz=float(hz[np.argmax(mismatch)]),
        listening=dict(order=order,comparisonOrder=comparison,gains=gains,headroom=headroom,qualification='Includes the unchanged training-selected incumbent and fixed observation-path ablations of the phase-aligned diagnostic. Coupled mechanics remain active. From archived float32 WAVs, no new native render or scoring; same performance and common gain.'),
        limits=['Whole-phrase mixed-development feature findings are not the equal-note evaluation score; do not compare their percentages interchangeably.',
            'Removal deltas and pair interactions are conditional and overlap. They cannot be added into causal ownership percentages.',
            'FIR differs slightly in magnitude and can pre-ring after delay compensation; no recovered radiation law or zero-latency native implementation.',
            'Neither observation grid beat the exact incumbent on registered training. These ablations do not change frozen selection.']))
    study.prior.audit(parent);save(out/'complete.json',study.prior.pins(out))
    print('Full-band crossover magnitude mismatch',float(mismatch.max()),flush=True)


def plot(out,reports):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import SymLogNorm
    edges=reports['iir-default']['schema']['frequencyEdgesHz']
    labels=[str(round(a))+'–'+str(round(b)) for a,b in zip(edges,edges[1:])]
    fig,ax=plt.subplots(figsize=(12,5),layout='constrained');x=np.arange(len(labels));width=.25
    for i,(name,r) in enumerate(reports.items()):
        ax.bar(x+(i-1)*width,r['fullError']['squaredOverReference'],width,label=name)
    ax.set_xticks(x,labels,rotation=45,ha='right')
    ax.set(title='Where combined error accumulates · same whole-phrase reference bands',xlabel='Reference-energy percentile bands (Hz)',ylabel='Squared magnitude error / full reference power')
    ax.legend();fig.savefig(out/'error-by-band.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(14,5),layout='constrained')
    names=list(reports['iir-default']['features'])
    matrices=[np.array([reports[m]['features'][n]['removalDeltaSquaredOverReference'] for n in names]) for m in ('iir-default','aligned-default')]
    limit=max(float(abs(m).max()) for m in matrices)
    for ax,method,values in zip(axes,('IIR assembly','Phase-aligned assembly'),matrices):
        im=ax.imshow(values,aspect='auto',cmap='RdBu_r',norm=SymLogNorm(linthresh=.001,vmin=-limit,vmax=limit))
        ax.set_xticks(x,labels,rotation=60,ha='right');ax.set_yticks(range(len(names)),names)
        ax.set(title=method,xlabel='Reference-energy percentile bands (Hz)')
    fig.colorbar(im,ax=list(axes),label='Removal Δ squared error / ref power (symmetric log scale)')
    fig.suptitle('Conditional feature removal · blue improves / red worsens · not causal shares')
    fig.savefig(out/'feature-removal-by-band.png',dpi=150);plt.close(fig)
