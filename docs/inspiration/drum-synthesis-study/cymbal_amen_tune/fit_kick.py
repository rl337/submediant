"""Fit a small kick wave family against spectral and energy summaries only."""
from pathlib import Path
from math import gcd
import json,sys
import numpy as np
from scipy import optimize,signal
from scipy.io import wavfile
from kick_learned import APPROVED,HAND_TUNED,BOUNDS,render
HOME=Path(__file__).resolve().parent
REF=HOME.parent/'cymbal_refs/amen_internal'
AMEN=HOME.parent/'cymbal_amen'
ANALYSIS_RATE=12000
DUR=.097
N=round(ANALYSIS_RATE*DUR)
NFFT=2048
F=np.fft.rfftfreq(NFFT,1/ANALYSIS_RATE)
EDGES=(0,90,130,160,200,250,300,500,1000,2600,6000)
GROUPS=np.array([(F>=a)&(F<b) for a,b in zip(EDGES,EDGES[1:])],dtype=float)
T_EDGES=(0,8,18,32,50,72,97)
TIME=np.array([(np.arange(N)>=round(a*ANALYSIS_RATE/1000))&(np.arange(N)<round(b*ANALYSIS_RATE/1000)) for a,b in zip(T_EDGES,T_EDGES[1:])],dtype=float)
WIN=signal.windows.tukey(N,alpha=.15)
NAMES=('main_low_hz','main_mid_hz','low_mode_gain','mid_mode_gain','upper_mode_gain','decay_scale','sub_gain','contact_gain')
SIGMA=np.array([18,20,.2,.2,.15,.25,.08,.05])
BW=np.array([.8,1,1,1,1,1.15,.85,.65,.35,.16])
TW=np.array([1.3,1.2,1.1,1,1,.9])

def profiles(x):
    S=(np.abs(np.fft.rfft(x*WIN,n=NFFT,axis=-1))**2)@GROUPS.T
    E=(x*x)@TIME.T
    S/=np.sum(S,axis=-1,keepdims=True)
    E/=np.sum(E,axis=-1,keepdims=True)
    return 10*np.log10(S+.001),10*np.log10(E+.001)

def load_targets():
    rate,raw=wavfile.read(REF/'Amen_KD.wav')
    a=raw.astype(float)
    if a.ndim==2:a=a.mean(axis=1)
    g=gcd(rate,ANALYSIS_RATE)
    a=signal.resample_poly(a,ANALYSIS_RATE//g,rate//g)
    env=np.sqrt(np.maximum(0,signal.fftconvolve(a*a,np.ones(round(.004*ANALYSIS_RATE))/round(.004*ANALYSIS_RATE),mode='same')))
    scores=json.loads((AMEN/'amen-events.json').read_text())
    rows=[]
    i=0
    for e in scores:
        if e['voice']!='kick' or e['bar']>4:continue
        i+=1
        if e['offset_ms'] is None:continue
        # Use the published onset as origin. The separated stem is only
        # about 17ms longer over 4 bars; choosing arbitrary per-hit phase
        # or a larger alignment window could fit separation artefacts.
        offset=e['at_frame']/24000-.09
        start=round(offset*ANALYSIS_RATE)
        pre=round(.009*ANALYSIS_RATE)
        zone=np.arange(max(0,start-pre),start+pre+1)
        threshold=.18*env[start:start+round(.038*ANALYSIS_RATE)].max()
        around=zone[env[zone]>=threshold]
        onset=int(around[0]) if len(around) else start
        y=a[onset:onset+N]
        rows.append(dict(bar=e['bar'],onset_s=onset/ANALYSIS_RATE,original_s=offset,
                         shift_ms=1000*(onset-start)/ANALYSIS_RATE,
                         seed=338+i%5,velocity=e['velocity'],y=y))
    return rows

def fit():
    rows=load_targets()
    sec=[np.array([x[key] for x in rows]) for key in ('bar','seed','velocity')]
    bars,seeds,vel=sec
    target_b,target_t=profiles(np.array([x['y'] for x in rows]))
    train=bars<=2
    hold=~train
    def eval(p,keep):
        S,T=profiles(np.array([render(p,int(seed),v,ANALYSIS_RATE,N) for seed,v in zip(seeds[keep],vel[keep])]))
        # Summary dB loss over per-hit attack RMS distributions, not waveform.
        band=np.average(np.abs(S-target_b[keep]),weights=BW,axis=1)
        env=np.average(np.abs(T-target_t[keep]),weights=TW,axis=1)
        return dict(band_mae_db=float(band.mean()),envelope_mae_db=float(env.mean()),
                    weighted_loss=float((.67*band+.33*env).mean()))
    def objective(p):
        soft=float(np.average(((np.asarray(p)-APPROVED)/SIGMA)**2))
        return eval(p,train)['weighted_loss']+.18*soft
    opt=optimize.differential_evolution(objective,BOUNDS,x0=np.array(HAND_TUNED),popsize=6,
                                       maxiter=21,rng=np.random.default_rng(337),polish=True,tol=.002)
    params=np.round(opt.x,6).tolist()
    train_scores={k:eval(p,train) for k,p in [('approved',APPROVED),('hand_tuned',HAND_TUNED),('learned',params)]}
    test_scores={k:eval(p,hold) for k,p in [('approved',APPROVED),('hand_tuned',HAND_TUNED),('learned',params)]}
    ans=dict(method='Weighted log proportional band energy and 0–97ms attack energy bins, 67/33%; 0.18 normalized quadratic anchor. No waveform matching. Source-free playback. Split by bar within ONE historical recording. Swept hit onset locally within ±9ms to compensate analysis stem offset only. Masked score hits omitted. 12kHz fit; renders 24kHz.',
             examples_train=int(train.sum()),examples_held=int(hold.sum()),nfev=opt.nfev,
             bands_hz=EDGES,energy_window_ms=T_EDGES,
             approved_parameters=dict(zip(NAMES,APPROVED)),hand_tuned_parameters=dict(zip(NAMES,HAND_TUNED)),
             parameter_bounds=dict(zip(NAMES,BOUNDS)),candidate_parameters=dict(zip(NAMES,params)),
             train=train_scores,held=test_scores,
             hits=[{k:v for k,v in x.items() if k!='y'} for x in rows])
    (HOME/'kick-learning.json').write_text(json.dumps(ans,indent=2)+'\n')
    print(json.dumps({k:v for k,v in ans.items() if k not in ('hits',)},indent=2))
if __name__=='__main__':fit()
