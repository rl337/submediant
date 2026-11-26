"""Summarize frozen geometry results without fitting or changing artifacts."""
import argparse
import json
import math
from hashlib import sha256
from pathlib import Path
import numpy as np


def read(path):return json.loads(path.read_text())
def digest(path):return sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def run(original,replacement,out):
    if out.exists():raise ValueError('Preserve reports')
    paths=[original/'protocol.json',replacement/'report.json',replacement/'frozen.json',replacement/'selected-details.json']
    pins={str(p.resolve()):digest(p) for p in paths};protocol,report,frozen,details=map(read,paths)
    out.mkdir(parents=True);summaries={}
    for role,arms in details.items():
        summaries[role]={}
        for name,records in arms.items():
            powers=[];shapes=[]
            for row in records:
                q=row['percentile'];a=q['reference']['totalPower'];b=q['predicted']['totalPower'];e=sum(v['squaredDiscrepancy'] for v in q['bands'])
                if a<=0 or b<=0:raise ValueError('Shape unavailable for silent signal')
                # E=R+P-2*dot(sqrt(referencePSD),sqrt(predictedPSD)).
                squared=1-(a+b-e)/(2*math.sqrt(a*b))
                if not -1e-10<=squared<=1+1e-10:raise ValueError('Invalid spectral identity')
                shapes.append(float(np.clip(squared,0,1)));powers.append(b/a)
            summaries[role][name]=dict(fullSpectrumShapeDistance=100*math.sqrt(float(np.mean(shapes))),medianPowerRatio=float(np.median(powers)),powerRatio10th90th=np.quantile(powers,[.1,.9]).tolist())
    best=frozen['best'];mix=best['mix'];rows=[r for r in frozen['trainingCandidates'] if r['mix']==mix]
    near=[r for r in rows if r['loss']<=best['loss']*1.05];geometries=protocol['geometries'];keys=['length','width','top','back','depth']
    region=dict(fixedMix=mix,count=len(near),ids=[r['geometry'] for r in near],ranges={k:[min(geometries[r['geometry']][k] for r in near),max(geometries[r['geometry']][k] for r in near)] for k in keys},qualification='Training-only no-inherited-body slice, fixed physical gain. Dry output retained. Non-finalists are not all numerically certified; not a set of successful physical instruments.')
    save(out/'summary.json',dict(shapeAndPower=summaries,replacementRegion=region,
        shapeDefinition='100*sqrt(equal-note mean Hellinger squared on full individual FFT-cell power shares), derived exactly from archived total powers and magnitude squared discrepancy. Gain-invariant, no fitted audio gain. Not the historical harmonic-share metric.',
        caveats='Isolated radiation shape includes its intentional700Hz bandwidth limitation. Power ratios expose fixed-calibration mismatch. No real-versus-real acceptance threshold has been established with this exact metric.'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,5,figsize=(17,4))
    for ax,key in zip(axes,keys):
        values=protocol['axes'][key];profile=[100*math.sqrt(min(r['loss'] for r in rows if geometries[r['geometry']][key]==v)) for v in values]
        ax.plot(np.array(values)*1000,profile,'o-');ax.set(xlabel=key+' (mm)',ylabel='Training error (%)');ax.grid(alpha=.2)
    fig.suptitle('No inherited body; fixed physical gain0.5; audible dry excitation retained\nProfiled minima: other dimensions vary; four receiver scenarios averaged')
    fig.tight_layout();fig.savefig(out/'replacement-profiles.png',dpi=150);plt.close(fig)
    source=Path(__file__);(out/source.name).write_bytes(source.read_bytes())
    save(out/'manifest.json',dict(inputs=pins,sourceHash=digest(source),files={p.name:digest(p) for p in out.iterdir()}))
    for name,value in pins.items():
        if digest(Path(name))!=value:raise ValueError('Input changed while reporting')
    print(out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('original',type=Path);p.add_argument('replacement',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.original,a.replacement,a.out)
