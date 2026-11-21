"""Diagnose tube-like ringing in delivered cymbal hits and test ablations."""
from __future__ import annotations
from pathlib import Path
import sys, json
import numpy as np
from scipy import signal
from scipy.io import wavfile

root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root))
from acoustics import describe,load,prepare,score
from fit_band_probe import Probe, RATE, SECONDS
from preset_pack import KEYS, NAMES


def narrow(x):
    stats=[]
    for a,b in [(0,.075),(.085,.285),(.3,.56),(.6,1.15)]:
        y=x[round(a*RATE):round(b*RATE)]
        if np.max(np.abs(y)) < np.max(np.abs(x))*1e-4:
            stats.append(None);continue
        f,ps=signal.periodogram(y,RATE,window='hann')
        ids,_=signal.find_peaks(ps)
        ids=sorted((i for i in ids if 180<=f[i]<=5500),key=lambda i:ps[i],reverse=True)
        best=ids[:5]
        center=best[0]
        span=(f>=f[center]-23)&(f<=f[center]+23)
        local=(f>=f[center]-190)&(f<=f[center]+190)&~span
        stats.append(dict(
            window_ms=[int(a*1000),int(b*1000)],
            strongest=round(f[center],1),
            prominence_db=round(10*np.log10(max(ps[center],1.e-20)/max(np.median(ps[local]),1.e-20)),2),
            narrow_46hz_energy_pct=round(100*np.sum(ps[span])/np.sum(ps),2),
            next_peaks=[round(f[i],1) for i in best[1:]],
            sub1200_energy_pct=round(100*np.sum(ps[f<1200])/np.sum(ps),2),
        ))
    return stats


def synthesize(v,preset,variant):
    p=Probe(v,338)
    q=[preset['parameters'][k] for k in KEYS]
    if variant=='no-ring':
        q[7]=0.
    if variant in ('no-knock','diffuse'):
        q[6]=0.
    if variant=='diffuse':
        # Keep the mean narrow layer's energy in this small, detuned cluster.
        # For open hat/crash only: suppress stable low rings rather than
        # losing the envelope and high frequency wash or changing ride ping.
        rng=np.random.default_rng(492)
        t=p.t
        modes=(1800,2310,2920,3550,4210,4840,5550,6400,7150,7960,9010)
        p.ring=np.zeros_like(t)
        for i,f in enumerate(modes):
            for spread in (.976,1.0,1.021):
                p.ring+=np.sin(2*np.pi*f*spread*t+rng.uniform(0,2*np.pi))*np.exp(-t*(12+i*.8)) / (i+4)**.84 / np.sqrt(3)
        q[7]*=.55
    y=p.synthesize(q)
    return y

if __name__=='__main__':
    refbase=root.parent/'cymbal_refs'/'raw_wav'
    out=Path(__file__).resolve().parent
    kit=json.loads((root/'rock'/'experimental-kit-presets.json').read_text())
    analysis={}
    for v in ('hhc','hho','crash','ride'):
        cutoff=SECONDS[v]
        waveform={'reference':load(refbase/f'{v}_vl3_rr1.wav',RATE)[168:]}
        for source in ('native-baseline','native-fit','band-probe'):
            waveform[source]=load(root/'rock'/f'{v}-{source}.wav',RATE)
        refs=[describe(prepare(load(refbase/f'{v}_vl3_rr{rr}.wav',RATE),RATE,cutoff),RATE) for rr in (1,2,3)]
        if v in ('hho','crash'):
            for stage in ('no-ring','no-knock','diffuse'):
                x=synthesize(v,kit['presets'][NAMES[v]],stage)
                wavfile.write(out/f'{v}-{stage}.wav',RATE,x.astype(np.float32))
                waveform[stage]=x
        analysis[v]={}
        for name,x in waveform.items():
            y=prepare(x,RATE,cutoff)
            z=describe(y,RATE)
            analysis[v][name]={'e90_ms':z['e90_ms'],'centroid_hz':z['centroid_hz'],
                'same-kit-heldout_loss':float(np.mean([score(z,r)['weighted_distance'] for r in refs])),
                'peaks':narrow(x if len(x)>RATE*1.15 else np.pad(x,(0,max(0,round(RATE*1.2)-len(x)))))}
    (out/'analysis.json').write_text(json.dumps(analysis,indent=2)+'\n')
