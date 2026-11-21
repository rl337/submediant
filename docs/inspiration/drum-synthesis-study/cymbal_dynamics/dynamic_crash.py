"""Bright, front-loaded crash cymbal: source-free damped inharmonic sheet modes."""
from __future__ import annotations
import numpy as np
from scipy import signal

RATE=24000
SECONDS=3.8
PRESETS = {
    "bright-metal": dict(tick=.043, tail_leak=.0039, plate=.057, shimmer=.98, decay=1.0),
    "shorter-metal":dict(tick=.052, tail_leak=.0029, plate=.056, shimmer=.93, decay=.73),
}
# Overlapping groups approximate successively higher modal density, not a
# harmonic instrument. Lowest drive stays above 1.4 kHz, avoiding pipe tones.
GROUPS=(
    # count, Hz bounds, gain, characteristic decay seconds, characteristic rise
    (33, 1450, 3100, .38, .48, .0024),
    (74, 2700, 5950, .75, .28, .0017),
    (95, 4950, 10350, .67, .095, .0008),
)

def synthesize(seed=338,velocity=.8,preset="bright-metal",choke=None, dynamic=True):
    """Return dry 24 kHz mono; seed can be varied each strike, no reference PCM."""
    if not 0<=velocity<=1:
        raise ValueError("velocity must be within [0,1]")
    p=PRESETS[preset]
    v=np.clip((velocity-.55)/.32,-1,1) if dynamic else 0.
    rng=np.random.default_rng(seed)
    n=round(RATE*SECONDS)
    t=np.arange(n)/RATE
    noise=rng.standard_normal(n)
    strike=signal.sosfilt(signal.butter(2,[2700,10500],btype="bandpass",fs=RATE,output="sos"),noise)
    strike=(1-np.exp(-t/.00028))*np.exp(-t/.006)*strike
    out=p['tick']*strike
    for i,(count,lo,hi,gain,decay,rise) in enumerate(GROUPS):
        decay *= np.exp(v * (.11, .48, 1.18)[i])
        gain *= np.exp(v * (-.14, .24, .62)[i])
        # Stratification fills rather than chords; random center jitter prevents
        # a regular bank from reading as one pitch or sounding like an echo comb.
        f=lo*(hi/lo)**((np.arange(count)+rng.uniform(.1,.9,count))/count)
        a=rng.uniform(.47,1.3,count)*gain/np.sqrt(count)
        l=decay*rng.uniform(.45,1.55,count)*p['decay']
        ph=rng.uniform(0,2*np.pi,count)
        bloom=rng.uniform(.6,1.4,count)*rise
        warble_hz=rng.uniform(2.5,8,count)
        moddepth=rng.uniform(.13,.75,count)*p['shimmer']
        for hz,amp,tau,phase,r,sh,m in zip(f,a,l,ph,bloom,warble_hz,moddepth):
            length=min(n,round(tau*7*RATE))
            tp=t[:length]
            # Lightly shifting phase and decay variance give a metallic shimmer
            # without adding a new delayed broadband swell.
            theta=2*np.pi*hz*tp+phase+m*np.sin(2*np.pi*sh*tp+phase/2)
            out[:length]+=p['plate']*amp*(1-np.exp(-tp/r))*np.exp(-tp/tau)*np.sin(theta)
    # Just a trace of high-band support; this entire layer falls from strike
    # time instead of blooming into a surf-like wash.
    hiss=signal.sosfilt(signal.butter(2,[3800,10500],btype="bandpass",fs=RATE,output="sos"),rng.standard_normal(n))
    out+=p['tail_leak']*hiss*(1-np.exp(-t/.0015))*np.exp(-t/(.11*p['decay']*np.exp(.4*v)))
    out*=np.minimum(1,np.maximum(0,SECONDS-t)/.05)
    if choke is not None:
        if choke<0:
            raise ValueError("choke must be nonnegative")
        at=round(choke*RATE)
        n_tail=min(120,n-at)
        if n_tail>0:
            out[at:at+n_tail]*=.5*(1+np.cos(np.linspace(0,np.pi,n_tail)))
            out[at+n_tail:]=0.
    return out*(velocity/.8)**1.15
