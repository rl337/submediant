"""Batch 35 measurements. Replay checkout and inputs in luthier2-brass-controls.md."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.signal import find_peaks
from scipy.integrate import quad
from scipy.optimize import brentq
from pyiv import get_injector

import prior
from prior import (LAB, BRAZZ, BellShelf, BrassVoices, DiodeLowpass, GuideBreath,
                   RetryLab, VentGuide, VentTransfer, cylinder, PITCH)
ROOT=Path('build/luthier2/brass35')
GESTURES=[(k,60,.8) for k in (*prior.LEVELS,.42,.60)]+[(.5,54,.4),(.5,67,.95)]


def capture():
    prior.capture()
    src=(prior.ROOT/'plain/host.cpp').read_text()
    src=src.replace('for(float drive :','int index=0;for(float drive :').replace(
        '0.71f}', '0.71f, 0.42f, 0.60f, 0.5f, 0.5f}')
    src=src.replace('voice.trigger(60, .8f,','voice.trigger(index==9?54:index==10?67:60, index==9?.4f:index==10?.95f:.8f,').replace(
        'fwrite(left.data()', '++index;fwrite(left.data()')
    for mode in ('plain','tapped'):
        folder=ROOT/mode
        folder.mkdir(exist_ok=True)
        (folder/'host.cpp').write_text(src)
        subprocess.run(['g++','-std=c++17','-O2','-ffp-contract=off','-I'+str(prior.ROOT/mode),
                        '-I'+str(BRAZZ),str(folder/'host.cpp'),'-o',str(folder/'host')],check=True)
        a,b=[subprocess.run([folder/'host'],capture_output=True,check=True) for _ in range(2)]
        for name,x,y in [('output',a.stdout,b.stdout),('taps',a.stderr,b.stderr)]:
            old=(prior.ROOT/mode/name).read_bytes()
            assert x==y and x[:len(old)]==old
            (folder/name).write_bytes(x)
            print(folder,name,len(x),sha256(x).hexdigest())
    assert (ROOT/'plain/output').read_bytes()==(ROOT/'tapped/output').read_bytes()


def rows():
    y=np.fromfile(ROOT/'tapped/output','<f4').reshape(-1,24000)
    taps=np.fromfile(ROOT/'tapped/taps','<f4').reshape(-1,24000,5)
    for gesture,output,table in zip(GESTURES,y,taps,strict=True):
        horn,cut,q,filtered,gain=table.T.astype(float)
        assert np.max(abs(output-gain*filtered))<1e-6 and np.ptp(q)==0
        assert np.all(np.ptp(cut.reshape(-1,48),axis=1)==0)
        yield gesture,output,horn,cut[::48],q[0],filtered


def baseline():
    prior.attack()
    for (drive,key,velocity),target,horn,cut,q,filtered in rows():
        if key==60:
            prior.compare('fixed',drive,target,prior.colored(LAB,True)(drive,PITCH,48000,24000))
        print('controls',drive,key,velocity,abs(cut-3800).max(),abs(np.diff(cut)).max())


def spacing():
    load=LAB.inject(VentTransfer)
    prior.qualify(load)
    f=np.arange(200,4501)/10
    cell=load.speed/48000
    a=round(2.8/3/cell)+1
    b=round(2.8/cell)-a
    z=.04*cell+2j*np.pi*f/48000
    for opening in (0.,.5):
        # Independent pressure and flow propagation from a normalized termination.
        p=np.cosh(z*b)+99*np.sinh(z*b)
        u=2.25*(np.sinh(z*b)+99*np.cosh(z*b))
        pole=np.exp(cell*opening*(.004/.00695)**2/(2*(.006+1.5*.004)))
        u+=p*2*(pole-1)/(1-np.exp(-2j*np.pi*f/48000))
        ref=(p*np.cosh(z*a)+u*np.sinh(z*a))/(u*np.cosh(z*a)+p*np.sinh(z*a))
        r,_=load.response(VentGuide(cylinder(),48000,opening,.9997247107409202,.37),f)
        lhs,rhs=[f[find_peaks(abs(v),height=2)[0]] for v in (ref,(1+r)/(1-r))]
        print('spacing',opening,lhs,rhs,np.diff(rhs))
        assert max(abs(lhs-rhs))<=.1 and max(abs(np.diff(lhs)-np.diff(rhs)))<=.1


if __name__=='__main__':
    {'capture':capture,'baseline':baseline,'spacing':spacing}[sys.argv[1]]()
