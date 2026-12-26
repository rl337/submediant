import json,numpy as np
from pathlib import Path
from hashlib import sha256
def observation(key, modes):
    raw=Path(key+'.f32').read_bytes()
    x=np.frombuffer(raw,'<f4').reshape(48000,2)
    assert np.isfinite(x).all() and (abs(x).max(axis=0)>0).all()
    y=np.abs(np.fft.rfft(x[2400:,0]*np.hanning(45600),480000))
    result=[]
    for hz in modes[:8]:
        a,b=int(np.ceil(hz*10*2**(-35/1200))),int(hz*10*2**(35/1200))
        i=a+np.argmax(y[a:b+1])
        result.append(float(i/10) if a<i<b and y[i]>y.max()*10**(-65/20) else None)
    return [sha256(raw).hexdigest(),result]
keys=[]
for line in open('scale.txt'):
    note,f,b,t,L,m,*modes=map(float,line.split())
    keys.append([int(note),f,b,t,L,m,modes,*observation('u'+str(int(note)),modes)])
wires=[]
for line in open('setback.txt'):
    key,n,f,b,L,a,d,r,c,modes=json.loads(line)
    wires.append([n,f,b,L,a,d,r,c,modes,*observation(key,f*np.array(modes))])
print(json.dumps(dict(keys=keys,wires=wires),allow_nan=False))
