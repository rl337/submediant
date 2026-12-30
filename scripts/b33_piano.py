"""Pair the original measurements and the registered interventions."""
import sys,json
from pathlib import Path
import numpy as np
from pyiv import get_injector
from acceptance import partials, ports, pianoports
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, Soundboard
from submediant.partial_drift import PartialDriftConfig,PartialEnvelope
from submediant.partial_motion import PartialBank,PartialTracker,ResidualFit
from submediant.piano_ports import PianoPortsConfig, PortTransfer
from submediant.felt_contact import PatchImpact, WirePatch, FeltLaw

trial='--trial' in sys.argv
def select(solver, system, pitches):
    from scipy.linalg import eigh
    lam, modes=eigh(system.stiffness, system.mass)
    ports=modes.T@system.ports
    drive=ports[:,0]+1j*ports[:,3]
    receiver=np.linalg.norm(ports[:,4:],axis=1)
    damping=np.diag(modes.T@system.damping@modes)
    w=2*np.pi*np.array(pitches)
    stiffness=abs(lam[:,None]-w*w+1j*damping[:,None]*w).min(axis=1)
    strength=abs(drive)*receiver/stiffness
    return solver.project(system,modes[:,np.argsort(-strength,kind='stable')[:10]])

def moving(service,target,centers,nominal):
    values=service.harmonics(target,16000,nominal,6,centers,.128)
    return -np.polyfit(centers,np.log(np.array(values).T),1)[0]

def bridge():
    inject=get_injector(FamilyCandidateConfig()).inject
    solver=inject(BridgeSolver)
    for pitches in [(82,110,147),(330,440,587),(1320,1760,2349)]:
        for pos in [.91,.58,.79]:
            strings=tuple(BridgeString(f,x,angle_rad=.24) for f,x in zip(pitches,(.07,.36,pos)))
            signals=[]
            for pins in (64,9):
                system=inject(BridgeAssembler).assemble(Soundboard(pins=pins),strings)
                trimmed=select(solver,system,pitches) if trial else solver.preview(system,pitches,10)
                signals.extend(ports.mobility(s,pitches) for s in (system,trimmed))
            ref,reduced,thin,both=signals
            def error(x,y=ref): return np.linalg.norm(x-y)/np.linalg.norm(ref)
            print('bridge',pitches[0],pos,error(reduced),error(thin),error(both),error(both,thin)-error(both,reduced))

def motion():
    inject=get_injector(PartialDriftConfig()).inject
    centers=np.linspace(.1,.9,81)
    for key,v,b,drift,measured,*_ in partials.cases([60,48,79])+[(53,.42,.0005,4,None),(71,.71,.0009,-4,None)]:
        nominal=440*2**((key-69)/12)
        damping,amp=partials.envelopes(v)
        if measured:
            clean=np.frombuffer(partials.reference(f'{key}.f32'),'<f4').astype(float)
            first=measured[0]
        else:
            first=nominal*np.sqrt(1+b)
            n=np.arange(1,7)
            ratio=2**(drift/(1200*16000))
            time=(np.arange(16000)+1)[:,None]
            cycles=nominal*n*np.sqrt(1+b*n*n)*np.expm1(time*np.log(ratio))/(ratio-1)/16000
            clean=(np.cos(2*np.pi*cycles)*amp).sum(axis=1)
        clean=partials.band(clean)
        seed,level={60:(37,.00015),48:(53,.0001),79:(91,.00025),53:(103,.0002),71:(127,.0002)}[key]
        white=np.random.default_rng(seed).standard_normal(16000)
        basis=np.stack((partials.band(white,70,1999),.5*partials.band(white,2000,6500)))
        basis*=level/partials.rms(basis.sum(axis=0))
        target=clean+basis.sum(axis=0)
        fit=inject(ResidualFit)
        gain=max(abs(fit.project(target,clean,basis)[0]-1))
        tracks=inject(PartialTracker).measure(target,16000,nominal,6,centers,.128)
        decay=[t.decay_per_second for t in tracks]
        if trial: decay=moving(inject(PartialEnvelope),target,centers,nominal)
        errors=[];retained=[]
        for slope,a in [(drift,amp),(0.,amp),(drift,partials.envelopes(v,.75)[1])]:
            raw=partials.band(inject(PartialBank).render(first,b,slope,a,16000))
            fitted=fit.project(target,raw,basis)[1]
            errors.append(partials.rms(target-fitted))
            retained.append(errors[-1]/partials.rms(target-raw))
        print('track',key,abs(1200*np.log2(tracks[0].initial_hz/first)),max(abs(t.cents_per_second-drift) for t in tracks),
              max(abs(decay-damping)),gain,*errors,min(errors[1:])/errors[0],min(retained[1:]))

def felt():
    patch=get_injector(PianoPortsConfig()).inject(PatchImpact)
    for row in Path(sys.argv[1]).read_text().splitlines():
        hz,count,width,memory,ref=json.loads(row)
        if not trial and count!=32:continue
        wire=WirePatch(tuple(hz*n for n in range(1,count+1)),.004,.13,width)
        for rate in (384000,768000):
            r=patch.release(FeltLaw(.008,2e9,2.3),wire,ref['speed'],rate,.008,strength=memory,relaxation_s=.00025)
            work=r.energy_j.sum()
            upper=r.energy_j[16:32].sum()/work
            print('felt',hz,count,rate,width,memory,upper,r.loop_j,r.velocity_m_s,abs(work-.005),r.elapsed_s,
                  abs(10*np.log10(upper/ref['upper'])),abs(r.loop_j-ref['loop']),abs(r.velocity_m_s-ref['velocity']))

def receiver():
    with pianoports.captures() as data:
        taps=data['taps']
    measure=get_injector(PianoPortsConfig()).inject(PortTransfer)
    for k in (0,1):
        values=[]
        for bank in taps[:,k]:
            for drive,velocity,pressure,_,output,_ in bank:
                values.append(measure.separate(drive*48000,velocity,pressure,output,floor=1e-12).output_per_pressure)
        print('receiver',k,max(abs(np.array(values)-1)))

if __name__=='__main__':
    receiver()
    motion()
    bridge()
    felt()
