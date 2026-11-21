"""A separate, sample-free model-capacity probe: envelope-shaped noise bands.

Not an integrated Submediant implementation. Reference waves are used only to
derive fitted scalar parameters and are not needed by synthesize().
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.optimize import differential_evolution

from acoustics import describe, load, prepare, score
from fit_current import plain

RATE=24000
BANDS=((120,450),(350,930),(750,1700),(1400,3100),(2500,5100),(4300,8100),(7000,11300))
SECONDS={"hhc":1.3,"hho":3.2,"ride":5.0,"crash":5.0}
DEFAULT={"hhc":(.11,.40,.001,.016), "hho":(.27,1.95,.002,.045), "ride":(.15,2.6,.001,.060), "crash":(.16,4.,.002,.055)}


class Probe:
    def __init__(self, voice, seed):
        self.voice=voice
        n=round(RATE*SECONDS[voice])
        self.t=np.arange(n)/RATE
        rng=np.random.default_rng(seed)
        # Orthogonal independent sources under the overlapping band responses.
        raw=rng.uniform(-1,1,(len(BANDS)+2,n))
        self.bands=np.array([signal.sosfilt(signal.butter(2,[lo,hi],btype="bandpass",
                                              fs=RATE,output="sos"),a)
                             for (lo,hi),a in zip(BANDS,raw)])
        std=np.std(self.bands,axis=1)
        self.bands=self.bands/std[:,None]
        self.transient=signal.sosfilt(signal.butter(2,4200,btype="high",
                                                  fs=RATE,output="sos"),raw[-2])
        self.knock=signal.sosfilt(signal.butter(2,[240,1200],btype="bandpass",
                                              fs=RATE,output="sos"),raw[-1])
        # Low-amplitude plate lines can emerge under band-limited wash rather
        # than being the only non-flat spectral structure. These generic
        # resonances are not extracted from sample PCM.
        fundamental=1500 if voice=="hhc" else 970 if voice=="hho" else 660
        self.ring=np.zeros(n)
        for i,m in enumerate((.66,1,1.31,1.53,1.87,2.13,2.42,2.73,3.05,3.44,3.81,4.21,4.67,5.14,5.63,6.17,6.8,7.51)):
            self.ring+=np.sin(2*np.pi*fundamental*m*self.t+rng.uniform(0,2*np.pi))*np.exp(-self.t*m*1.2)/(i+3)**.9

    def synthesize(self,q):
        t=self.t
        fast_rt60, slow_rt60, fast_attack, slow_attack, slow_mix, tick_mix, stickmix, ringmix=q[:8]
        amplitude=10**(np.asarray(q[8:15])/20)
        # One tilt value lets the high spectrum drop faster (or slower) than
        # the lows, independent of initial spectral balance.
        tilt=q[15]
        band_numbers=np.linspace(-1,1,len(BANDS))
        slow_rt60s=slow_rt60*2**(band_numbers*tilt)
        fast=(1-np.exp(-t/fast_attack))*np.exp(-np.log(1000)*t/fast_rt60)
        slow=(1-np.exp(-t/slow_attack))[None,:]*np.exp(-np.log(1000)*t[None,:]/slow_rt60s[:,None])
        mix=np.sum(self.bands*(fast[None,:]+slow_mix*slow)*amplitude[:,None],axis=0)
        mix+=self.transient*tick_mix*np.exp(-t/.004)
        mix+=self.knock*stickmix*(1-np.exp(-t/.002))*np.exp(-t/.026)
        mix+=self.ring*ringmix*(1-np.exp(-t/.0007))*np.exp(-np.log(1000)*t/(slow_rt60*.7))
        return mix*.04


def main(z):
    from collections import defaultdict
    voice=z.voice
    paths = [(z.refs/f"{voice}_vl{vl}_rr{rr}.wav",split)
             for vl,split in [(2,"fit"),(3,"same-kit-heldout")] for rr in (1,2,3)]
    for name in z.fit_extra:
        paths.append((Path(name),"fit"))
    for tag,name in (s.partition("=")[::2] for s in z.independent):
        paths.append((Path(name),tag))
    st=lambda x:describe(prepare(x,RATE,SECONDS[voice]),RATE)
    targets=[(p,split,st(load(p,RATE))) for p,split in paths]
    train=[f for _,split,f in targets if split=="fit"]
    # Completely separate noise seeds for optimized features and final QA.
    fitting=Probe(voice,138)
    other=Probe(voice,338)
    baseline=st(load(z.out/f"{voice}-native-baseline.wav",RATE))
    nativefit=st(load(z.out/f"{voice}-native-fit.wav",RATE))
    default=list(DEFAULT[voice])+[.55,.08,.03,.10]+[-10,-10,-7,-5,-7,-8,-12]+[-.30]
    lo,hi={"hhc":(.15,.95), "hho":(.5,3.5),"ride":(.6,6.0),"crash":(.8,6.0)}[voice]
    bounds=[(.035, .55), (lo,hi), (.0002,.045),(.003,.25),(.05,2), (0,1.2),
            (0,1.1), (0,.7)] + [(-34,-1)]*7 + [(-1.05,1.05)]
    best=float("inf"); num=0
    def cost(q):
        nonlocal best,num
        d=st(fitting.synthesize(q))
        err=np.mean([score(d,f)["weighted_distance"] for f in train])
        # Favor broad, smooth voicing over mic-specific narrow coloring.
        roughness=.055*np.mean(np.abs(np.diff(q[8:15],n=2)))
        penalty=.35*max(0,np.max(q[8:15])-np.min(q[8:15])-22)/22
        value=err+roughness+penalty
        num+=1
        if value<best:
            best=value
            print(voice,num,round(value,4),flush=True)
        return value
    result=differential_evolution(cost,bounds,rng=np.random.default_rng(572),x0=default,
                                  popsize=5,maxiter=z.iters,polish=False,tol=.004)
    params=np.round(result.x,5)
    after=other.synthesize(params)
    wavfile.write(z.out/f"{voice}-band-probe.wav",RATE,after.astype(np.float32))
    so=st(after)
    out=defaultdict(list)
    for path,split,d in targets:
        out[split].append({"reference":str(path),"target":plain(d),"baseline":score(baseline,d),
                           "native_fit":score(nativefit,d),"probe":score(so,d)})
    keys=["fast_rt60_s","slow_base_rt60_s","fast_rise_s","slow_rise_s","slow_gain","tick_gain",
          "soft_knock_gain","ring_gain",*[f"band_{lo}_{hi}_db" for lo,hi in BANDS],"slow_spectral_tilt_octaves"]
    payload={"voice":voice,"native_compatibility":False,"train_synthesis_seed":138,"check_synthesis_seed":338,
             "observables":plain(so),"evaluations":num,
             "parameters":dict(zip(keys,params)),
             "reports":out}
    (z.out/f"{voice}-band-probe.json").write_text(json.dumps(payload,indent=2)+"\n")
    print("completed",voice,num,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("voice",choices=SECONDS)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--refs",type=Path,required=True)
    p.add_argument("--independent",nargs="+",default=[])
    p.add_argument("--fit-extra",nargs="+",default=[])
    p.add_argument("--iters",type=int,default=19)
    main(p.parse_args())
