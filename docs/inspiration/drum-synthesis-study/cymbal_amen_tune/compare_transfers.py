"""QC: shape distance by band, independent of global gain. Not a listening metric."""
import json, sys, subprocess, math
from pathlib import Path
import numpy as np
from scipy.signal import welch,resample_poly
from scipy.io import wavfile
R=24000
a=Path(__file__).resolve().parent.parent/'cymbal_refs'/'amen_internal'
d=Path(__file__).resolve().parent.parent/'cymbal_amen'
bars=json.loads((d/'amen-render-manifest.json').read_text())['bars_s']
n=round((bars[4]-bars[0]-.15)*R)
lead=round(bars[0]*R)
spl=round((bars[2]-bars[0])*R)
def load(p):
    r,y=wavfile.read(p)
    y=y.astype(float)
    if y.ndim>1: y=y.mean(axis=-1)
    g=math.gcd(r,R)
    return resample_poly(y,R//g,r//g) if r!=R else y
def shape(x):
    f,p=welch(x,R,nperseg=4096)
    edges=[35,65,90,130,200,320,500,800,1250,2000,3150,5000,8000,10000,11800]
    s=np.array([10*np.log10(max(1e-24,p[(f>=lo)&(f<hi)].sum())) for lo,hi in zip(edges[:-1],edges[1:])])
    return s-s.mean()
w=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(a/'wiki-context.ogg'),'-ar',str(R),'-ac','1','-f','f32le','-'])
y=np.frombuffer(w,'<f4')
q=round(4.59*R)
refs={'wiki':y[q:q+n],'research':load(a/'AmenBrotherBreakNorm_MIX.wav')[:n]}
report={}
for file,start in zip(sys.argv[1::2],sys.argv[2::2]):
    x=load(file); i=round(float(start)*R)+lead; x=x[i:i+n]
    assert len(x)>=n-4
    report[str(file)+'@'+start]={}
    for k,z in refs.items():
        report[str(file)+'@'+start][k]=[round(float(np.std(shape(x[c])-shape(z[c]))),3)
          for c in (slice(0,None),slice(0,spl),slice(spl,None))]
print(json.dumps(report,indent=2))
