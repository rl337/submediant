"""Train only on mid microphone RR1–3. RR4 is an untouched test; OH RR4 is sensitivity."""
from __future__ import annotations
import itertools, json, sys, subprocess
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
from cymbal_model import BANDS, CENTERS, EARLY, MS, RATE, STRENGTHS, contours, synthesize

DIR=Path(__file__).resolve().parent
REF=DIR.parent/'cymbal_refs'/'raw_wav'
POLS=('fixed','attack','decay','combined')
TRAIN=(1,2,3)
TEST=4
# windows per score: same for every candidate; first 50 ms vs 50–1580 ms.
EDGES=np.round(MS*RATE/1000).astype(int)
SOSS=[signal.butter(6,[a,b],fs=RATE,btype='bandpass',output='sos') for a,b in zip(BANDS[:-1],BANDS[1:])]

def extract(x):
    x=x[:EDGES[-1]]
    gain=np.mean(x[:EDGES[3]]**2)
    y=np.asarray([signal.sosfilt(s,x) for s in SOSS])
    acc=np.cumsum(np.c_[np.zeros(len(y)),y*y],axis=1)
    power=np.diff(acc[:,EDGES],axis=1)/np.diff(EDGES)
    return 10*np.log10(np.maximum(power/max(1e-20,gain),1e-8)),10*np.log10(gain)

def reference(kind,layer,rr,mic='mid'):
    if rr==TEST:
        f=DIR/'rr4'/f'{mic}_{kind}_vl{layer}_rr{rr}.flac'
        x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-ac','1','-ar',str(RATE),'-f','f32le','-']),dtype='<f4').astype(float)
    else:
        f=REF/f'{kind}_vl{layer}_rr{rr}.wav'
        fs,x=wavfile.read(f)
        assert fs==48_000
        x=signal.resample_poly(x.mean(axis=1)/2**31,1,2)
    y=signal.sosfilt(signal.butter(2,1800,fs=RATE,btype='high',output='sos'),x)
    env=np.convolve(y*y,np.ones(24)/24,'same')
    onset=max(0,np.flatnonzero(env>.002*np.max(env[:int(.4*RATE)]))[0]-12)
    return extract(x[onset:])

def core(refs):
    shape=np.array([[r[0] for r in level] for level in refs]).mean(axis=1)
    db=np.array([[r[1] for r in level] for level in refs]).mean(axis=1)
    slope=(shape[-1]-shape[0])/2.
    base=shape.mean(axis=0)
    attack_s=(slope[:,EARLY]*np.diff(MS)[EARLY]).sum(axis=1)/np.diff(MS)[EARLY].sum()
    decay_s=slope-attack_s[:,None]
    decay_s[:,EARLY]=0.
    # Coarse smoothness damps warbly parameter movement from peculiar takes.
    decay_s[:,3:]=(np.pad(decay_s[:,3:],((0,0),(1,1)),mode='edge')[:,:-2]+2*decay_s[:,3:]
                   +np.pad(decay_s[:,3:],((0,0),(1,1)),mode='edge')[:,2:])*.25
    return dict(base=base.tolist(),attack=attack_s,decay=decay_s,attack_gain_db_per_u=(db[-1]-db[0])/2)

def profile_with(core,sg,sd):
    return dict(base=core['base'],attack=(sg*core['attack']).tolist(),
                decay=(sd*core['decay']).tolist(),attack_gain_db_per_u=core['attack_gain_db_per_u'])

def loss(x,y):
    err=np.abs(x-y)
    return np.array([err[:,EARLY].mean(),err[:,~EARLY].mean(),err.mean()])

def tune(kind,x):
    # Shrink the excitation and tail slopes with independent regularization.
    # Cross-validation is done only within training. No RR4 file is loaded here.
    opts={}; folds=[]
    for k in range(len(TRAIN)):
        q=core([[r for i,r in enumerate(group) if i!=k] for group in x])
        f=np.stack([group[k][0] for group in x])
        folds.append((q,f))
    for pol in POLS:
        sg=[0,.4,.7,1,1.2] if pol in ('attack','combined') else [0]
        sd=[0,.4,.7,1,1.2] if pol in ('decay','combined') else [0]
        def val(pair):
            a,b=pair
            errs=[loss(contours(profile_with(q,a,b),v,pol),actual[i]) for q,actual in folds
                  for i,v in enumerate(STRENGTHS)]
            e=np.mean(errs,axis=0)
            return float(.35*e[0]+.65*e[1])
        p=min(itertools.product(sg,sd),key=val); opts[pol]=(p,val(p))
    # Architecture selection is frozen from internal training only.
    sel=min(POLS,key=lambda p:opts[p][1])
    return opts,sel

def main():
    reports={}; shipped={}
    kinds=('crash','ride')
    trained={}
    for kind in kinds:
        x=[[reference(kind,l,rr) for rr in TRAIN] for l in (1,2,3)]
        opts,sel=tune(kind,x); co=core(x)
        profs={p:profile_with(co,*opts[p][0]) for p in POLS}
        shipped[kind]=dict(profs[sel], selected_policy=sel)
        trained[kind]=opts,sel,profs
    (DIR/'profile.json').write_text(json.dumps(shipped,indent=2))
    (DIR/'selection-frozen.json').write_text(json.dumps({k:{'cv':trained[k][0],'selected':trained[k][1]} for k in kinds},indent=2))
    if '--train-only' in sys.argv: return
    for kind in kinds:
        opts,sel,profs=trained[kind]
        # Isolated test on fresh synthetic realizations (never used in fitting).
        d={}; mc=profs[sel]
        for pol in POLS:
            sim=[[extract(synthesize(kind,v,seed,policy=pol,profile=profs[pol],seconds=1.72))[0]
                  for seed in (881,101,721,59)] for v in STRENGTHS]
            d[pol]={}
            for mic in ('mid','oh'):
                references=[reference(kind,l,TEST,mic)[0] for l in (1,2,3)]
                per=np.asarray([[loss(r,y) for y in preds] for r,preds in zip(references,sim)])
                d[pol][mic]={'attack_tail_overall_db_mae':per.mean(axis=(0,1)).round(3).tolist(),
                             'per_layer':per.mean(axis=1).round(3).tolist()}
        reports[kind]={'selection':opts,'selected':sel,'reference_test':'mid RR4 + OH RR4 sensitivity (same hits)',
                       'metrics':d}
    (DIR/'test-report.json').write_text(json.dumps(reports,indent=2))
    print(json.dumps(reports,indent=2))

if __name__=='__main__': main()
