"""Replay bridge comparisons in a checkout with the full repository history."""
import contextlib
import io
import json
import runpy
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from scipy.linalg import eigh
from submediant.luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, Soundboard
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_sparse_bridge import MomentBridge, PreparedMomentBridge

ROOT = Path("build/luthier2/bridge35")
ROOT.mkdir(parents=True,exist_ok=True)

def historical(name):
    return subprocess.check_output(['git','show',name])

def restore(key):
    path=ROOT/key.split('/')[-1]
    path.write_bytes(historical(key))
    return runpy.run_path(str(path))

cost=restore('e488404:scripts/b34_cost.py')
modes=restore('d72ebf9:scripts/b34_modes.py')
pitches=cost['PITCHES']
views=((0.,0.),(.3,-.4),(-.65,.15))
positions=(.91,.58,.79,.46,.84)
orders=((1,1),(2,1),(1,2),(3,1),(2,2),(1,3))
inject=get_injector(FamilyCandidateConfig()).inject
solver=inject(BridgeSolver)
def emit(**data):
    print(json.dumps(data,allow_nan=False), flush=True)

def relative(a,b):
    assert np.linalg.norm(b)>0
    return float(np.linalg.norm(a-b)/np.linalg.norm(b))

def fields(system):
    return [getattr(system,name) for name in ('mass','stiffness','damping','ports')]

def controls():
    frozen=json.loads(historical('e488404:scripts/b34_cost_frozen.json'))['controls']
    for group in pitches:
        for cls in (BridgeAssembler,MomentBridge,PreparedMomentBridge):
            model=cost['assembler'](cls)
            for i,j in [(0,0),(0,1),(1,0),(1,1),(0,1),(0,0)]:
                board=cost['boards'](cls)[i]
                strings=cost['sets'](group)[j]
                data,response,ns=cost['system_reading'](model.assemble(board,strings),group)
                control='BridgeAssembler' if cls is BridgeAssembler else 'MomentBridge'
                assert data==frozen[str((group,i,j,control))]
                emit(control=cls.__name__,group=group,layout=(i,j),norm=data['norm'],sha=data['response'])
    for names,digest in [(['round','rank'],'9269817e839bbbc1ada26d1a243a733bc68ad44b63d6892fd8dde27d90d7ec45'),
                         (['greedy'],'0459d8add92dbc2155b064792d2353cd9af67faf8b36e1563be73ed56abd9e23')]:
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            for name in names: modes['compare'](name)
        assert sha256(out.getvalue().encode()).hexdigest()==digest
        emit(control=names,digest=digest)

def calibration(hz,view,board):
    # Mid-plane at z=0. Direct Gauss integration of each separable sine field.
    nodes,w=np.polynomial.legendre.leggauss(48)
    k=2*np.pi*hz/343
    area=1.
    for axis,length in enumerate((board.length_m,board.width_m)):
        x=(nodes+1)*length/2
        shape=np.sin(np.pi*np.outer(x/length,np.array(orders)[:,axis]))
        area*=np.exp(1j*np.outer(k*view[axis],x))@(shape*w[:,None]*length/2)
    if view==(0.,0.):
        exact=np.array([4*board.length_m*board.width_m/(np.pi**2*m*n) if m%2 and n%2 else 0 for m,n in orders])
        assert np.max(abs(area-exact))<1e-14
    return 1j*1.2*hz[:,None]*np.exp(-1j*k[:,None]*10)*area/10

def field(system,hz,basis):
    reduced=solver.project(system,basis) if basis is not None else system
    s=2j*np.pi*hz[:,None,None]
    f=reduced.ports[:,0]+1j*reduced.ports[:,3]
    matrix=reduced.stiffness+s*reduced.damping+s*s*reduced.mass
    velocity=s[:,0,:]*np.linalg.solve(matrix,f)
    return velocity if basis is None else velocity@basis.T

def reduced_basis(system,hz):
    # Retain the backprojection that is discarded by the original greedy solver.
    _,base=eigh(system.stiffness,system.mass)
    target=modes['response'](system,hz)
    while base.shape[1]>10:
        def score(j):
            reduced=solver.project(system,np.delete(base,j,axis=1))
            return np.linalg.norm(modes['response'](reduced,hz)-target)
        base=np.delete(base,min(range(base.shape[1]),key=score),axis=1)
    return base

def scores(responses,hz):
    ref,trim,thin,both=responses
    for keep in (np.ones(len(hz),bool),np.arange(len(hz))%4!=0):
        norm=np.linalg.norm(ref[keep])
        assert norm>0
        def error(a,b=ref):
            return np.linalg.norm((a-b)[keep])/norm
        yield [error(trim),error(thin),error(both),error(both,thin)-error(both,trim)]

def receivers(candidate=None):
    for group in pitches:
        hz=np.arange(np.ceil(.7*min(group)),int(1.1*max(group))+1)
        board=Soundboard(pins=64)
        reference=[calibration(hz,v,board) for v in views]
        for x in positions:
            strings=tuple(BridgeString(f,pos,angle_rad=.24) for f,pos in zip(group,(.07,.36,x)))
            fields_,port=[],[]
            for pins in (64,9):
                s=inject(BridgeAssembler).assemble(Soundboard(pins=pins),strings)
                for base in (None,reduced_basis(s,hz[::4])):
                    velocity=field(s,hz,base)
                    fields_.append(velocity[:,:len(orders)])
                    port.append(velocity@s.ports[:,4:])
            for v,ref in zip(views,reference,strict=True):
                row=ref if candidate is None else candidate(board,hz,v)
                errors=[relative(row,ref)]
                pressures=[]
                for velocity in fields_:
                    expected=(velocity*ref).sum(axis=1)
                    observed=(velocity*row).sum(axis=1)
                    errors.append(relative(observed,expected))
                    pressures.append(observed)
                assert max(errors)<1e-10
                emit(group=group,x=x,view=v,port=list(scores(port,hz)),pressure=list(scores(pressures,hz)),error=max(errors))

def run_cases(cls):
    cost['stat']()
    for p in pitches:
        for i in (0,1):
            for context in ('cold','warm'):
                cost['compare_time'](p,cls,context,i)
        cost['compare_time'](p,cls,'miss',None)
    cost['stat']()

def exact_weights():
    # w = A.T (A A.T)^-1 t. Use symmetry to retain only even powers.
    from fractions import Fraction as Q
    dense=[Q(2*i-63,63) for i in range(64)]
    nodes=[Q(i-4,4) for i in range(9)]
    matrix=[[sum(x**(2*i+2*j) for x in nodes) for j in range(4)]+
            [sum(x**(2*i) for x in dense)/64] for i in range(4)]
    for i in range(4):
        matrix[i]=[v/matrix[i][i] for v in matrix[i]]
        for j in range(4):
            if i!=j:matrix[j]=[a-matrix[j][i]*b for a,b in zip(matrix[j],matrix[i],strict=True)]
    result=[sum(row[-1]*x**(2*i) for i,row in enumerate(matrix)) for x in nodes]
    assert min(result)>0
    for n in range(7):
        assert sum(w*x**n for w,x in zip(result,nodes,strict=True))==sum(x**n for x in dense)/64
    return np.array(result,float)

class Analytic(PreparedMomentBridge):
    implementation_id='nine-node-rational'
    weights=exact_weights()
    def pin_masses(self,board):
        assert board.pins==9
        return self.weights*board.bridge_kg

def analytic():
    for group in pitches:
        models=[cost['assembler'](cls) for cls in [BridgeAssembler,MomentBridge,Analytic]]
        for i,j in [(0,0),(0,1),(1,0),(1,1),(0,1),(0,0)]:
            strings=cost['sets'](group)[j]
            systems=[m.assemble(cost['boards'](type(m))[i],strings) for m in models]
            matrices=[fields(s) for s in systems]
            readings=[cost['system_reading'](s,group) for s in systems]
            a,b,c=(r[1] for r in readings)
            emit(group=group,layout=(i,j),delta=[float(np.max(abs(x-y))) for x,y in
                 zip(matrices[1],matrices[2],strict=True)],sweep_ns=[r[2] for r in readings],
                 exact=readings[1][0]==readings[2][0],dense=relative(c,a),cubic=relative(c,b))
    run_cases(Analytic)

def pressure():
    from submediant.modal_ports import BaffledPanelReceiver, ModalPortsConfig
    receiver=get_injector(ModalPortsConfig()).inject(BaffledPanelReceiver)
    receivers(lambda board,hz,v:receiver.coefficients(board,hz,v,10.))

if __name__=='__main__':
    if sys.argv[1]=='baseline':
        controls()
        receivers()
    elif sys.argv[1]=='timing':
        run_cases(PreparedMomentBridge)
    elif sys.argv[1]=='analytic':analytic()
    elif sys.argv[1]=='pressure':pressure()
    else:raise ValueError('Select baseline, timing, analytic or pressure')
