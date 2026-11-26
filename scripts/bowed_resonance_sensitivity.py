"""Preserve primary results; test a between-harmonic brightness boundary and body tails."""
import argparse,json
from pathlib import Path
from collections import defaultdict
import numpy as np
from scripts.bowed_resonance_study import audit
from scripts.urmp_phrase_study import save,digest

def run(study,matched,out):
    audit(study);audit(matched)
    if out.exists():raise ValueError('Preserve sensitivity results')
    rows=json.loads((study/'samples.json').read_text())['rows'];by_key={r['key']:r for r in rows};summary=json.loads((study/'summary.json').read_text());hz=np.fft.rfftfreq(8192,1/24000)
    dynamic_rows=[]
    for group in summary['dynamicMatches']:
        if group['retuned']!='FALSE':continue
        values={}
        for dynamic in ('pp','ff'):
            r=by_key[group['keys'][dynamic]];f=r['preprocessing']['f0']
            with np.load(study/'samples'/f"{r['index']:04d}.npz") as data:
                values[dynamic]={name:float(data[name][hz>=4.5*f].sum()/data[name].sum()) for name in ('reference','model')}
        dynamic_rows.append(dict(family=group['family'],keys=group['keys'],referenceDelta=values['ff']['reference']-values['pp']['reference'],modelDelta=values['ff']['model']-values['pp']['model']))
    dynamics=[]
    for family in ('violin','viola','cello'):
        rr=[r for r in dynamic_rows if r['family']==family]
        dynamics.append(dict(family=family,triples=len(rr),medianReferenceDeltaPoints=100*float(np.median([r['referenceDelta'] for r in rr])),medianModelDeltaPoints=100*float(np.median([r['modelDelta'] for r in rr])),referenceIncreaseFraction=float(np.mean([r['referenceDelta']>0 for r in rr]))))
    body=[]
    for family in ('violin','viola','cello'):
        for source in ('iowa','tinysol'):
            rr=[r for r in rows if r['source']['family']==family and r['source']['source']==source]
            shape=[r['report']['bodyDisabled']['shapeErrorPercent']-r['report']['shapeErrorPercent'] for r in rr]
            fixed=[r['report']['bodyDisabled']['fixedGainErrorPercent']-r['report']['bodyDisabled']['originalFixedGainErrorPercent'] for r in rr]
            body.append(dict(family=family,source=source,n=len(rr),shapeMedian=float(np.median(shape)),shapeP95Absolute=float(np.percentile(abs(np.array(shape)),95)),shapeMin=float(min(shape)),shapeMax=float(max(shape)),fixedP95Absolute=float(np.percentile(abs(np.array(fixed)),95)),fixedMin=float(min(fixed)),fixedMax=float(max(fixed))))
    control=json.loads((matched/'report.json').read_text());neighbors=[]
    for family,center in (('violin',8),('violin',9),('viola',8),('cello',9)):
        eligible=[]
        for r in control['rows']:
            if r['family']!=family:continue
            h={v['harmonic']:v for v in r['signedShares']}
            if all(k in h and h[k]['iowaDeltaDb'] is not None and h[k]['tinysolDeltaDb'] is not None for k in (center-1,center,center+1)):eligible.append(h)
        neighbors.append(dict(family=family,center=center,jointlyQualifiedPairs=len(eligible),harmonics=[dict(harmonic=k,iowaMedian=float(np.median([r[k]['iowaDeltaDb'] for r in eligible])),tinysolMedian=float(np.median([r[k]['tinysolDeltaDb'] for r in eligible]))) for k in (center-1,center,center+1)]))
    report=dict(inputs={str(p/'complete.json'):digest(p/'complete.json') for p in (study,matched)},scriptSha256=digest(Path(__file__)),method='Sensitivity only: boundary4.5*qualifiedF0 avoids bisecting H4. Original4F0 result unchanged. Body intervention changes summarized with upper tails, not just median.',dynamics=dynamics,dynamicRows=dynamic_rows,body=body,notchNeighbors=neighbors)
    save(out,report);print(json.dumps({k:report[k] for k in ('dynamics','body','notchNeighbors')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('study','matched','output'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.study,a.matched,a.output)
