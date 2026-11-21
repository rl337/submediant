from __future__ import annotations
import json,sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.optimize import differential_evolution
from pedal_chick import *

folder=Path(__file__).parent
sys.path.insert(0,str(folder.parent/'cymbal_fit'))
from acoustics import describe,load,prepare,score
ref_dir=folder.parent/'cymbal_refs'/'raw_wav'
base_path=folder.parent/'cymbal_fit'/'rock'/'hhc-band-probe-balanced.wav'
d=lambda x:describe(prepare(x,RATE,.65),RATE)
sources={'fit':[ref_dir/f'hhp_vl2_rr{rr}.wav' for rr in [1,2,3]],
         'held':[ref_dir/f'hhp_vl3_rr{rr}.wav' for rr in [1,2,3]]}
data={k:[(str(p),d(load(p,RATE))) for p in paths] for k,paths in sources.items()}
t,b=layers(137)
from pedal_chick import _render
target=[a for _,a in data['fit']]
def loss(q):
    x=d(_render(q,t,b))
    return np.mean([score(x,a)['weighted_distance'] for a in target])
bounds=[(.05,.95),(.004,.50),(.003,.45),(.001,.03),(.012,.063),(.004,.060),(.0008,.024),(.01,1.6),(.006,.050)]
op=differential_evolution(loss,bounds,x0=INITIAL,popsize=5,maxiter=45,polish=False,rng=np.random.default_rng(198))
p=np.round(op.x,7).tolist()
current=synthesize(params=p)
wavfile.write(folder/'pedal-chick-fit.wav',RATE,current.astype(np.float32))
model=d(current);baseline=d(load(base_path,RATE))
report={k:[dict(path=f,reference={k_:a[k_] for k_ in ('e50_ms','e90_ms','centroid_hz')},baseline_closed_stick=score(baseline,a),fitted=score(model,a)) for f,a in items] for k,items in data.items()}
report['parameters']=p
report['observables']={k:model[k] for k in ('e50_ms','e90_ms','centroid_hz')}
report['evaluations']=op.nfev
(folder/'pedal-chick-fit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report['observables']),p,flush=True)
for k in ['fit','held']:
 print(k,[round(float(np.mean([a[j]['weighted_distance'] for a in report[k]])),2) for j in ('baseline_closed_stick','fitted')])
