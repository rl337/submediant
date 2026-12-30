"""Registered force paths, keeping the frozen historical scoring process separate."""
from pathlib import Path
import ast,sys
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from scipy.signal import resample_poly

d=Path('build/luthier2/batch35')
prior=d.parent/'batch34'
rows=(prior/'ports').read_text().splitlines()+(d/'new').read_text().splitlines()
assert len(rows)==14
names=('direct','bearing','rail','both')

def score(trial):
    from submediant.luthier_smooth_transfer_study import TransferConfig,TransferMeasurement,normalized
    meter=get_injector(TransferConfig()).inject(TransferMeasurement).meter
    for i,row in enumerate(rows):
        k,v,_,original=row.split(maxsplit=3)
        dry,old=ast.literal_eval(original)
        event=f'{k}-{v}'
        with np.load((prior if i<10 else d)/f'{event}.npz') as x:
            target=x['target'].tobytes()
            assert meter.score(target,normalized(x['dry']))==dry
            values=[]
            for name in names if trial else names[:1]:
                y=np.load(d/f'{event}-{name}.npy')
                result=meter.score(target,normalized(y))
                values.extend((result['shape'],result['magnitude']))
            if i<10: assert values[0]==float((prior/'scores').read_text().splitlines()[i].split()[4])
            print(k,v,dry['shape'],old['shape'],*values,flush=True)

def add_paths(key,service,x,direct,refs):
    # Convert host impulses to held forces at each support. Apply the
    # archived global piano and hammer gains exactly once, as on the wire.
    raw=np.fromfile(d/f'{key}.raw','<f4').astype(float).reshape(48000,11)
    assert np.isfinite(raw).all() and np.all(np.linalg.norm(raw[:,:2],axis=0)>0)
    bearing,rail,net=np.split(raw[:,2:],3,axis=1)
    error=np.linalg.norm(bearing+rail-net)/np.linalg.norm(net)
    assert error<1e-5
    def observe(drives):
        return resample_poly(sum(service.radiate(48000*j,48000,**refs[-i])
                                 for i,j in enumerate(drives.T,1)),1,2)[:24000]
    factor=x['level']*.44999802748305723*.36
    a,b=factor*observe(bearing),factor*observe(rail)
    print(key,error,np.linalg.norm(raw[:,0]),np.linalg.norm(raw[:,1]),
          np.linalg.norm(bearing),np.linalg.norm(rail),np.linalg.norm(a),np.linalg.norm(b))
    for name,delta in zip(names[1:],(a,b,a+b),strict=True):
        np.save(d/f'{key}-{name}.npy',direct+delta)

def measure(trial):
    from submediant.piano_ports import PianoPortsConfig,PortTransfer
    service=get_injector(PianoPortsConfig()).inject(PortTransfer)
    def read(path):return np.fromfile(path,'<f4').astype(float).reshape(5,2,48000,4)
    taps=np.concatenate([read(prior/'first.f32'),read(d/'seats.f32')])
    refs={}
    for k,(pulse,check) in zip([48,57,60,63,72,52,69,-1,-2,-3],taps,strict=True):
        j,v,p,mic=pulse.T
        assert j[0]>0 and not j[1:].any() and np.linalg.norm(v)>0 and np.array_equal(p,mic)
        refs[k]=dict(impulse_ns=float(j[0]),pressure_pa=p)
        expected=check[:,2]
        result=service.radiate(check[:,0]*48000,48000,**refs[k])[:48000]
        error=np.linalg.norm(result-expected)/np.linalg.norm(expected)
        assert error<.001
        print('port',k,error)
    for i,row in enumerate(rows):
        k,v=row.split()[:2]
        key=f'{k}-{v}'
        with np.load((prior if i<10 else d)/f'{key}.npz') as x:
            pressure=service.radiate(np.repeat(x['force'],2),48000,**refs[int(k)])
            direct=x['level']*(resample_poly(pressure,1,2)[:24000]+x['sym'])
            if i<10:np.testing.assert_array_equal(direct,np.load(prior/f'{key}.npy'))
            if not trial: np.save(d/f'{key}-direct.npy',direct)
            else: add_paths(key,service,x,direct,refs)

if __name__=='__main__':
    {'measure':measure,'score':score}[sys.argv[1]]('--trial' in sys.argv)
