"""Batch 35 measurements. Replay checkout and inputs in luthier2-brass-controls.md."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.signal import find_peaks
from scipy.integrate import quad
from scipy.optimize import brentq
from pyiv import get_injector

import prior
from prior import (LAB, RegisterMeter, BRAZZ, BellShelf, BrassVoices, DiodeLowpass, GuideBreath,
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



class Curved(GuideBreath):
    def _opening_scale(self, impedance, gap):
        return super()._opening_scale(impedance, gap)*np.sqrt(gap)


class CurveConfig(RetryLab):
    def get_guide_breath_class(self):return Curved


def lips():
    spacing()
    lab=get_injector(CurveConfig())
    voice=lab.inject(GuideBreath)
    rectangle=LAB.inject(GuideBreath)
    load=lab.inject(VentTransfer)
    z=load.density*load.speed/(np.pi*cylinder().radius_m**2)
    for gap in (0.,.25,1.,2.,3.):
        width=.009*np.sqrt(gap)
        area=quad(lambda x:.0003*(gap-(x/.009)**2),-width,width)[0]
        for delta in (-7800,-4600,-2400,2400,4600,7800):
            def balance(p):
                drop=delta-p
                return p-z*area*np.sign(drop)*np.sqrt(2*abs(drop)/load.density)
            ref=brentq(balance,min(0.,delta),max(0.,delta))
            got=voice._flow_pressure(delta,z,gap)
            base=rectangle._flow_pressure(delta,z,gap)
            print('slit',gap,delta,ref,base,got,abs(got-ref))
            assert abs(got-ref)<1e-7 and (gap!=1 or got==base)
    prior.branches(lab)
    continuation(lab)


def continuation(lab):
    voice = lab.inject(GuideBreath)
    meter = lab.inject(RegisterMeter)
    starts = {}
    pairs = []
    groups = {}
    for lip, vent, pressure in product((50,95,145), (0.,.5), (2400,4600,7800)):
        guide = VentGuide(cylinder(),48000,vent,.9997247107409202,.37)
        steady = voice.blow(guide,pressure,lip,72000)
        hz = []
        for start in (lip,50,145):
            tuning = np.r_[np.full(12000,start), np.linspace(start,lip,12000,endpoint=False),
                           np.full(48000,lip)]
            wave = voice.follow(guide,pressure,tuning)
            if start == lip:
                assert np.max(abs(wave-steady)) < 1e-9
            prefix = starts.setdefault((start,vent,pressure), wave[:12000])
            assert np.max(abs(prefix-wave[:12000])) < 1e-8
            measured = meter.read(wave,48000,12000,band=(20.,450.))
            ok = [meter.periodic(x,48000,12000,band=(20.,450.)) for x in (wave,wave[-48000:])]
            print('path',lip,vent,pressure,start,*ok,measured.last_hz,
                  measured.minimum_db,measured.change_db)
            hz.append(measured.last_hz if all(ok) else 0.)
        retained = [v for v in hz[1:] if v]
        groups.setdefault((lip,vent),[]).extend(retained)
        spread = 1200*np.log2(max(retained)/min(retained)) if len(retained)==2 else None
        pairs.append(spread is not None and spread>=700)
        print('RE61',lip,vent,pressure,*hz,spread)
    for key, hz in groups.items():
        print('supply',*key,len(hz),1200*np.log2(max(hz)/min(hz)) if hz else None)
    print('RE61 pairs',sum(pairs))




def autonomous():
    from submediant.brass_color import BrassCutoff
    law,diode,shelf,voice=map(LAB.inject,(BrassCutoff,DiodeLowpass,BellShelf,BrassVoices))
    # Form predictions from the gestures before reading any measurement.
    candidates=[]
    for drive,key,velocity in GESTURES:
        schedule=law.held(key,velocity,48000,24000,48)
        assert np.array_equal(schedule,law.held(key,velocity,48000,24000,48))
        native=shelf.radiate(np.arctanh(voice.hybrid(0.,PITCH,48000,24000)),.56)
        sound=diode.modulated(native,48000,schedule,48,.65+11.5*.26**2,drive,
                              low_gain=.74,band_gain=.52)
        candidates.append((schedule,sound))
    for (schedule,sound),row in zip(candidates,rows(),strict=True):
        (drive,key,velocity),target,horn,cut,q,filtered=row
        print('schedule',drive,key,velocity,abs(schedule-cut).max(),abs(cut-3800).max(),abs(np.diff(cut)).max())
        if key!=60:continue
        def error(seq):
            value=diode.modulated(horn,48000,seq,48,float(q),drive,low_gain=.74,band_gain=.52)
            return np.linalg.norm(value-filtered)/np.linalg.norm(filtered)
        pinned,frozen=error(cut),error(np.full_like(cut,3800.))
        print('filter',drive,pinned,frozen,error(schedule))
        assert pinned<1e-5 and frozen>.01
        passed=prior.compare('autonomous',drive,target,sound)
        print('XA38',drive,passed)

if __name__=='__main__':
    {'capture':capture,'baseline':baseline,'spacing':spacing,'lips':lips,'attack':autonomous}[sys.argv[1]]()
