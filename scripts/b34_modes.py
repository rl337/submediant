"""Reduced port comparisons. Select on a subset of each register sweep."""
import sys
import numpy as np
from pyiv import get_injector
from scipy.linalg import eigh
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, Soundboard

def response(system,hz):
    s=2j*np.pi*hz[:,None,None]
    excitation=system.ports[:,0]+1j*system.ports[:,3]
    matrix=system.stiffness+s*system.damping+s*s*system.mass
    return s[:,0,:]*(np.linalg.solve(matrix,excitation)@system.ports[:,4:])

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

def prune(solver,system,hz):
    _,base=eigh(system.stiffness,system.mass)
    target=response(system,hz)
    while base.shape[1]>10:
        def score(j):
            reduced=solver.project(system,np.delete(base,j,axis=1))
            return np.linalg.norm(response(reduced,hz)-target)
        remove=min(range(base.shape[1]),key=score)
        base=np.delete(base,remove,axis=1)
    return solver.project(system,base)

def compare(method):
    inject=get_injector(FamilyCandidateConfig()).inject
    solver=inject(BridgeSolver)
    for pitches in [(82,110,147),(330,440,587),(1320,1760,2349)]:
        hz=np.arange(np.ceil(.7*min(pitches)),int(1.1*max(pitches))+1)
        for pos in [.91,.58,.79,.46,.84]:
            strings=tuple(BridgeString(f,x,angle_rad=.24) for f,x in zip(pitches,(.07,.36,pos)))
            signals=[]
            for pins in (64,9):
                system=inject(BridgeAssembler).assemble(Soundboard(pins=pins),strings)
                if method=='round':reduced=solver.preview(system,pitches,10)
                elif method=='rank':reduced=select(solver,system,pitches)
                else:reduced=prune(solver,system,hz[::4])
                signals.extend(response(s,hz) for s in (system,reduced))
            ref,trim,thin,both=signals
            for view in ['all','unused']:
                keep=np.ones(len(hz),bool) if view=='all' else np.arange(len(hz))%4!=0
                def error(x,y=ref):
                    return np.linalg.norm((x-y)[keep])/np.linalg.norm(ref[keep])
                print(method,pitches[0],pos,view,error(trim),error(thin),error(both),
                      error(both,thin)-error(both,trim))

if __name__=='__main__':
    for method in sys.argv[1:]:compare(method)
