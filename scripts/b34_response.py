"""Predict the isolated direct path. Keep the RE21 normalized meter separate."""
from pathlib import Path
import sys
import numpy as np
from scipy.signal import resample_poly
from pyiv import get_injector

folder=Path(sys.argv[1])
keys=[48,57,60,63,72]
def predict():
    from submediant.piano_ports import PortTransfer, PianoPortsConfig
    transfer=get_injector(PianoPortsConfig()).inject(PortTransfer)
    a,b=[(folder/name).read_bytes() for name in ('first.f32','second.f32')]
    assert a==b
    taps=np.frombuffer(a,'<f4').astype(float).reshape(5,2,48000,4)
    references={}
    for key,(pulse,check) in zip(keys,taps,strict=True):
        j,v,p,out=pulse.T
        assert j[0]>0 and not j[1:].any() and np.linalg.norm(v)>0 and np.array_equal(p,out)
        drive,velocity,pressure,mic=check.T
        assert np.array_equal(pressure,mic)
        references[key]=dict(impulse_ns=float(j[0]),pressure_pa=p)
        predicted=transfer.radiate(drive*48000,48000,**references[key])
        # Independently sum delayed velocity responses without interpreting them as pressure.
        motion=np.zeros_like(v)
        for i in np.flatnonzero(drive):
            motion[i:]+=drive[i]/j[0]*v[:-i]
        for measured,estimate in ((pressure,predicted[:48000]),(velocity,motion)):
            error=np.linalg.norm(estimate-measured)/np.linalg.norm(measured)
            print(key,'relative',error)
            assert error<.001
    rows=(folder/'ports').read_text().splitlines()
    assert len(rows)==10
    for row in rows:
        pitch,velocity=row.split()[:2]
        with np.load(folder/f'{pitch}-{velocity}.npz') as event:
            # A held frame at 24 kHz spans two equal forces on the board clock.
            force=np.repeat(event['force'],2)
            pressure=transfer.radiate(force,48000,**references[int(pitch)])
            direct=resample_poly(pressure,1,2)[:24000]
            candidate=event['level']*(direct+event['sym'])
            np.save(folder/f'{pitch}-{velocity}.npy',candidate)

def score():
    from submediant.luthier_smooth_transfer_study import TransferConfig,TransferMeasurement,normalized
    import ast
    meter=get_injector(TransferConfig()).inject(TransferMeasurement).meter
    for row in (folder/'ports').read_text().splitlines():
        pitch,velocity,_,original=row.split(maxsplit=3)
        dry,r01=ast.literal_eval(original)
        with np.load(folder/f'{pitch}-{velocity}.npz') as event:
            target=event['target'].tobytes()
            assert meter.score(target,normalized(event['dry']))==dry
            trial=meter.score(target,normalized(np.load(folder/f'{pitch}-{velocity}.npy')))
            print(pitch,velocity,dry['shape'],r01['shape'],trial['shape'],trial['magnitude'],
                  trial['shape']<=min(.85*dry['shape'],r01['shape']))

if __name__=='__main__':
    if sys.argv[2]=='predict':predict()
    elif sys.argv[2]=='score':score()
    else:raise ValueError('Choose predict or score')
