"""Reproduce concise cross-corpus evidence for proposed next physics experiments."""
import argparse,json
from pathlib import Path
import numpy as np
from scripts.urmp_phrase_study import save,digest
from scripts.bowed_resonance_study import audit

def run(many,matched,events,out):
    for folder in (many,matched,events):audit(folder)
    if out.exists():raise ValueError('Preserve findings')
    summary=json.loads((many/'summary.json').read_text());control=json.loads((matched/'report.json').read_text());protocol=json.loads((many/'protocol.json').read_text());notches=[]
    for family,h in (('violin',8),('violin',9),('viola',8),('cello',9)):
        rr=[s for r in control['rows'] if r['family']==family for s in r['signedShares'] if s['harmonic']==h and s['iowaDeltaDb'] is not None and s['tinysolDeltaDb'] is not None]
        beta=protocol['seeds'][family]['bow_fraction']
        notches.append(dict(family=family,harmonic=h,eligibleMatchedPairs=len(rr),bothBelowMinus3Db=sum(s['iowaDeltaDb']<-3 and s['tinysolDeltaDb']<-3 for s in rr),
            medianIowaDeltaDb=float(np.median([s['iowaDeltaDb'] for s in rr])),medianTinysolDeltaDb=float(np.median([s['tinysolDeltaDb'] for s in rr])),
            bowFraction=beta,sourceSineFactorDb=float(20*np.log10(abs(np.sin(np.pi*h*beta)))),
            qualification='Source formula factor only; not predicted complete model/reference error. Consistent with source-law notch, not proof of an alternative physical law.'))
    dynamics=[]
    for family in ('violin','viola','cello'):
        rr=[r for r in summary['dynamicMatches'] if r['family']==family and r['retuned']=='FALSE']
        dynamics.append(dict(family=family,unprocessedMatchedTriples=len(rr),medianReferenceFfMinusPpAbove4F0Share=float(np.median([r['referenceFfMinusPp'] for r in rr])),
            medianModelFfMinusPpAbove4F0Share=float(np.median([r['modelFfMinusPp'] for r in rr])),referenceIncreaseFraction=float(np.mean([r['referenceFfMinusPp']>0 for r in rr]))))
    body=[{k:r[k] for k in ('family','source','recordings','bodyRemovalShapeDeltaMedian','bodyRemovalFixedDeltaMedian','attackMedian','interiorMedian','attackWorseFraction')} for r in summary['groups']]
    report=dict(inputs={str(folder/'complete.json'):digest(folder/'complete.json') for folder in (many,matched,events)},script_sha256=digest(Path(__file__)),
        variability=[r for r in control['summary'] if r['resolvedStratum']=='all'],supportStrata=[r for r in control['summary'] if r['resolvedStratum']!='all'],
        commonNotches=notches,matchedDynamics=dynamics,bodyAndTiming=body,performanceEvents=json.loads((events/'summary.json').read_text()),syntheticSensitivity=control['syntheticSensitivity'])
    save(out,report);print(json.dumps(dict(commonNotches=notches,matchedDynamics=dynamics),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('many','matched','events','output'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.many,a.matched,a.events,a.output)
