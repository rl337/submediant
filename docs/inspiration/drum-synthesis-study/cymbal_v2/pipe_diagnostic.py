"""Pin the :04 stock-groove hit sequence and isolate its exact dry stems."""
from pathlib import Path
import json
import numpy as np
from scipy.signal import periodogram,find_peaks
from groove_ab import events_for_phrase
from native import RATE,frame,run_kit
from render import wav

HERE=Path(__file__).resolve().parent
manifest=json.loads((HERE/'groove-manifest.json').read_text())
gain=manifest['outputs']['rock-stock']['gain']
all_stems=run_kit(events_for_phrase(),9)
cymbal_ids=('hi-hat','ride','crash')
drum_ids=('kick','snare','high-tom','low-tom','floor-tom')
drums=sum(all_stems[k] for k in drum_ids)
cymbals=sum(all_stems[k] for k in cymbal_ids)
np.testing.assert_allclose(drums+cymbals,all_stems['out'],rtol=0,atol=1e-15)
start,end=3.00,4.22
cut=slice(frame(start),frame(end))
takes=[('full',all_stems['out']),('cymbals',cymbals),('kick/snare',drums)]
padding=np.zeros(frame(.42))
segments={label:round(i*(end-start+.42),4) for i,(label,_) in enumerate(takes)}
signal=np.concatenate([np.concatenate([x[cut],padding]) if i<len(takes)-1 else x[cut] for i,(_,x) in enumerate(takes)])
summary=[]
for t in (3.12,3.37,3.62,3.87):
    events=[dict(piece=e.piece,id=e.id,velocity=e.velocity,zone=e.zone.value if hasattr(e,'zone') else None)
            for e in events_for_phrase() if e.frame==frame(t)]
    r=slice(frame(t),frame(t+.15))
    energy={i: float(np.sqrt(np.mean(all_stems[i][r]**2))*gain) for i in (*cymbal_ids,'kick','snare')}
    peaks={}
    for i in (*cymbal_ids,'kick','snare'):
        s=all_stems[i][r]
        if not np.any(s): continue
        f,y=periodogram(s,RATE,window='hann',nfft=16384)
        top,_=find_peaks(y)
        peaks[i]=[round(f[k],1) for k in sorted(top,key=lambda k:y[k],reverse=True)[:5]]
    summary.append(dict(t=t,events=events,first_150ms_stem_rms=energy,prominent_bins_hz=peaks))
output=wav(HERE/'pipe-stem-diagnostic.wav',signal,gain)
(HERE/'pipe-stem-diagnostic.json').write_text(json.dumps(dict(
    stock_excerpt_s=[start,end],segment_start_s=segments,notes='Exact dry stock stems with the delivered master gain, no solo normalization. Extra dB not added to quieter stems. Stem RMS includes prior ringing tails and is not additive.',events=summary,output=output),indent=2)+'\n')
