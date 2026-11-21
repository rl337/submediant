"""Sample-free velocity-conditioned cymbal model. Profiles contain only fitted features."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from scipy import signal

RATE = 24_000
BANDS = np.array([300, 750, 1500, 3000, 6000, 10_500])
MS = np.array([0, 8, 20, 50, 90, 150, 240, 360, 520, 720, 960, 1250, 1580])
CENTERS = (MS[:-1]+MS[1:])/2000
EARLY = CENTERS < .05
STRENGTHS = (.24, .56, .88)
PACKAGE=Path(__file__).resolve().with_name('profile.json')

def contours(profile, strength, policy):
    """Decibels in RMS relative to full 0–50 ms attack RMS. A v=0 note is silent."""
    if policy not in ('fixed','attack','decay','combined'): raise ValueError(policy)
    u=np.clip((strength-STRENGTHS[1])/(STRENGTHS[2]-STRENGTHS[1]),-1,1)
    target = np.array(profile['base'],dtype=float)
    if policy in ('attack','combined'): target += u*np.array(profile['attack'])[:,None]
    if policy in ('decay','combined'): target += u*np.array(profile['decay'])
    return target

def synthesize(kind='crash', strength=.56, seed=0, *, policy='combined', seconds=3.8,
               profile=None, attack_match=False, choke=None):
    """Return dry mono. No reference waveform is read or used to render."""
    if kind not in ('crash','ride') or not 0<=strength<=1 or seconds<.16: raise ValueError
    if profile is None: profile=json.loads(PACKAGE.read_text())[kind]
    if choke is not None and choke<0: raise ValueError
    n=round(RATE*seconds); t=np.arange(n)/RATE
    if strength==0: return np.zeros(n)
    rng=np.random.default_rng(seed); out=np.zeros(n)
    target=contours(profile,strength,policy)
    fgrid=np.fft.rfftfreq(n,1/RATE)
    common_impact=(1-np.exp(-t/.00065))
    for i,(lo,hi) in enumerate(zip(BANDS[:-1],BANDS[1:])):
        # A density floor and stratification avoid accidental pipe-like tones.
        count=(16,27,44,66,92)[i]
        f=lo*(hi/lo)**((np.arange(count)+rng.uniform(.12,.88,count))/count)
        ph=rng.uniform(0,2*np.pi,count)
        amp=rng.uniform(.72,1.24,count)/np.sqrt(count/2)
        phase=2*np.pi*f[:,None]*t+ph[:,None]
        modal=np.sum(amp[:,None]*np.sin(phase+rng.uniform(.1,.7,count)[:,None]*np.sin(
            2*np.pi*rng.uniform(1.6,9.4,count)[:,None]*t+ph[:,None]/2)),axis=0)
        white=np.fft.rfft(rng.normal(size=n))
        white*=((fgrid>=lo)&(fgrid<hi))
        noise=np.fft.irfft(white,n=n)
        noise/=np.sqrt(np.mean(noise*noise)+1e-20)
        # Weighted randomness, not a sampled tail. Ride mode share is higher.
        tone_share=(.42,.45,.52,.40,.23)[i] if kind=='ride' else (.32,.35,.42,.39,.30)[i]
        carrier=(tone_share**.5*modal+(1-tone_share)**.5*noise)
        db=np.interp(t,CENTERS,target[i])
        beyond=np.maximum(0,t-CENTERS[-1])
        db-=beyond*np.clip(-(target[i,-1]-target[i,-3])/(CENTERS[-1]-CENTERS[-3]),13,52)
        out += carrier * 10**(db/20)
    out*=common_impact
    # Normalize to one attack reference; the learned velocity gain is logically
    # independent from attack brightness and relative tail.
    out/=np.sqrt(np.mean(out[:int(.05*RATE)]**2)+1e-20)
    if not attack_match:
        u=(strength-STRENGTHS[1])/(STRENGTHS[2]-STRENGTHS[1])
        out*=.055*min(strength/STRENGTHS[0],1)*10**(u*profile['attack_gain_db_per_u']/20)
    else: out*=.055
    out*=np.clip((seconds-t)/.042,0,1)
    if choke is not None:
        where=round(RATE*choke)
        if where<n:
            rel=min(n-where,round(.005*RATE))
            out[where:where+rel]*=.5+.5*np.cos(np.linspace(0,np.pi,rel))
            out[where+rel:]=0.
    return out
