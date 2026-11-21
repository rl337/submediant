"""Fit parameterized accent/ghost SNARE features to AudioLabs separated data."""
from pathlib import Path
import json,sys
import numpy as np
from scipy import signal
from scipy.optimize import differential_evolution
from scipy.io import wavfile
from snare_optimized import synthesize,NEUTRAL
p=Path(__file__).resolve().parent
ws=p.parent
sys.path[:0]=[str(ws/'cymbal_fit'),str(ws/'cymbal_amen/snare_check')]
from acoustics import load
from snare_wire import synthesize as approved
from snare_tuned import synthesize as hand
RATE=24000
D=.104
n0=round(RATE*D)
cuts=[0,160,300,550,1000,1600,2500,3700,5500,8500,12001]
time_edges=np.round(RATE*np.array([0,.006,.013,.024,.039,.060,.086,.104])).astype(int)
freqs=np.fft.rfftfreq(4096,1/RATE)
idx=[np.searchsorted(freqs,x) for x in cuts]
ref_path=ws/'cymbal_refs/amen_internal'
e=json.loads((ref_path/'amen_events.json').read_text())['events']
ref=load(ref_path/'Amen_SD.wav',RATE)
high=signal.sosfilt(signal.butter(2,1050,btype='high',fs=RATE,output='sos'),ref)
# Compare whole struck-hit shape, not phases or any PCM values.
def feature(x):
 x=x[:n0]
 # Mild taper on tail of observed region, stable across fit and holdout.
 fade=np.minimum(1,(n0-np.arange(n0))/160)
 mg=np.abs(np.fft.rfft(x*fade,4096))**2
 bands=np.array([np.sum(mg[a:b]) for a,b in zip(idx[:-1],idx[1:])])
 sq=np.cumsum(np.r_[0,x*x])
 time=np.diff(sq[time_edges])
 pkg=np.r_[10*np.log10(np.maximum(bands/bands.sum(),1e-5)),
           10*np.log10(np.maximum(time/time.sum(),1e-5))]
 return pkg
def best_onset(ev):
    target=round(ev['seconds']*RATE)
    left=max(0,target-round(.012*RATE)); right=target+round(.021*RATE)
    x=high[left:right]
    # Peak 4-ms HF window is a robust anchor. Lead with 1ms, which measures
    # the snare attack instead of locking to a later separated-stem peak.
    power=np.convolve(x*x,np.ones(96),mode='valid')
    j=int(np.argmax(power))
    first=np.flatnonzero(power[:j+1]>.35*power[j])[0]
    return max(0,left+first-24)
weight=np.r_[np.array([.20,.75,1,1,1,.9,.75,.45,.2,.15]),np.array([.92,1,1,1,1,.8,.4])]
weight[:10]*=.63/weight[:10].sum();weight[10:]*=.37/weight[10:].sum()
def distance(x,y):
    diff=np.abs(x-y)
    return float(weight@diff),float(weight[:10]@diff[:10]/.63),float(weight[10:]@diff[10:]/.37)
def average(a):
    return np.mean(a,axis=0)
def fit(gh):
    name='ghost' if gh else 'snare'
    sel=[x for x in e if x['voice']==name]
    true={}
    for i,t in enumerate(sel):
        j=best_onset(t)
        a=ref[j:j+n0]
        true.setdefault('fit' if t['bar']<=2 else 'held',[]).append(feature(a))
    # Two seeds in fitting, 3 disjoint seeds in spectral validation.
    # Fit latent envelope, not one fortuitous noise draw.
    vs=.25 if gh else .9
    seeds={'fit':[340,341], 'held':[343,733,1345]}
    bounds=[(.78,1.90),(.70,1.80),(.58,1.20),(.72,1.40),(.45,1.10),(.55,1.35),(.74,1.07)]
    def measure(fn,split):
        fs=[feature(fn(seed=sd,velocity=vs,ghost=gh)) for sd in seeds[split]]
        return average([distance(a,b) for a in fs for b in true[split]])
    def objective(v):
        r=measure(lambda **kw:synthesize(values=v,**kw),'fit')[0]
        # Log-domain L2 keeps small sample fitting from making extreme tonal changes.
        return r+.5*float(np.mean(np.log(v)**2))
    tuned=differential_evolution(objective,bounds,x0=NEUTRAL,maxiter=19,popsize=4,
                                polish=False,rng=np.random.default_rng(338),tol=.005)
    q=np.round(tuned.x,6).tolist()
    functions={'approved':approved,'manual':hand,'optimized':lambda **kw:synthesize(values=q,**kw)}
    results={m:{split:{k:float(v) for k,v in zip(('score','frequency_db_mae','envelope_db_mae'),measure(fn,split))}
                 for split in true} for m,fn in functions.items()}
    report=dict(voice=name,evaluations=tuned.nfev,reference_counts={k:len(v) for k,v in true.items()},params=q,
                parameter_names=['fundamental','lower_heads','head_stack','low_wire','middle_wire','high_wire','decay_stretch'],
                scores=results)
    return report
out={k:fit(g) for k,g in [('accent',False),('ghost',True)]}
(p/'snare-optimized-report.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
