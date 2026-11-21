"""Controlled soft/medium/hard audition. The paired hits have equal energy."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
def make(out, pieces, order=('gain','both'), rate=24000):
    body=[]
    manifest={}
    gaps={'Crash':1.40, 'Ride':1.40, 'High tom':.58, 'Low tom':.58}
    anchors={'Crash':0.,'Ride':4.25,'High tom':8.48,'Low tom':10.3}
    velocities=(.24,.56,.88)
    n=round(12.14*rate)
    for j,stage in enumerate(order):
        y=np.zeros(n)
        for piece,fn in pieces.items():
            manifest.setdefault(stage,{})[piece]=[round(j*(n/rate+.5)+anchors[piece]+i*gaps[piece],2) for i in range(3)]
            for i,v in enumerate(velocities):
                window=gaps[piece]-.07
                a=np.asarray(fn(v,stage,500+i))[:round(window*rate)].copy()
                b=np.asarray(fn(v,order[0],500+i))[:len(a)]
                rms=np.sqrt(np.dot(a,a)); target=np.sqrt(np.dot(b,b))
                if not rms: raise ValueError('silent hit')
                a *= target/rms
                f=min(round(.035*rate),len(a))
                a[-f:]*=np.linspace(1,0,f)
                # Normalize each piece once to keep the instrument switch intelligible,
                # preserving soft:hard levels and chosen-stage A/B transfers.
                peak=np.max(np.abs(fn(.88,order[0],502)[:round(window*rate)]))
                a *= .68/max(1e-6,peak)
                at=round((anchors[piece]+i*gaps[piece])*rate); y[at:at+len(a)]+=a
        body.append(y)
    x=np.concatenate([body[0],np.zeros(round(.5*rate)),body[1]])
    x*=.89/max(.89,np.max(np.abs(x)))
    assert np.all(np.isfinite(x)) and np.max(abs(x))<.99
    wavfile.write(out,rate,np.round(32767*x).astype(np.int16))
    Path(out).with_suffix('.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
    import sys
    here=Path(__file__).resolve().parent
    sys.path[:0]=[str(here/'cymbals'),str(here/'toms'),str(here.parent/'validated_cymbals'),str(here.parent/'validated_toms')]
    from cymbal_model import synthesize
    import cymbal_model
    import tom
    cy=json.loads(cymbal_model.PACKAGE.read_text())
    to=json.loads(Path(tom.__file__).with_name('fit.json').read_text())
    def cym(kind):
        return lambda v,s,k: synthesize(kind,v,k,policy={'gain':'fixed','both':'combined'}[s],seconds=1.5,profile=cy[kind])
    def tm(kind):
        return lambda v,s,k: tom.synth(to[kind],v,s,k)
    make(here/'Percussion-velocity-fixed-vs-fitted.wav',{'Crash':cym('crash'),'Ride':cym('ride'),'High tom':tm('htom_center'),'Low tom':tm('ltom_center')})
