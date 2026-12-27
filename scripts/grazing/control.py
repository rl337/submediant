from math import tau
from pathlib import Path
import numpy as np
from scipy.linalg import expm
from scipy.integrate import solve_ivp

rate=24000
w=tau*220
def head(hz):
    k=180
    a=k/.002
    b=k/.004
    matrix=np.array([[0,1,0,0],[-w*w-a,-2,a,0],[0,0,0,1],[b,0,-(tau*hz)**2-b,-50.]])
    if not hz:
        matrix[3]=0
    step=expm(matrix/rate)
    state=np.array([0.,.7,0.,0.])
    samples=[]
    for _ in range(3600):
        state=step@state
        samples.append(state[0])
    return np.r_[samples,state[1]]

def contact(stiffness,receiver):
    def derivative(t,y):
        x,v,z,u,work=y
        k=50 if receiver else 0.
        return [v,-w*w*x-2*v+(k*(z-x)-stiffness*max(0,x-.00018))/.002,
                u,-(tau*receiver)**2*z-4*u+k*(x-z)/.002,max(0,k*z*v)]
    result=solve_ivp(derivative,(0,.05), [0,.7,0,0,0],method='DOP853',rtol=1e-10,atol=1e-14,
                     t_eval=np.arange(1,1201)/rate,max_step=1/rate)
    assert result.success
    return np.r_[result.y[0],result.y[-1,-1]]

def sweep(gain):
    y=[-1.,0.,-1.]
    rows=[]
    for force in np.r_[np.arange(-20,21),np.arange(19,-21,-1)]/20:
        def derivative(t,y):
            x,v,z=y
            return [v,x-x**3-v+gain*z+force,2*(x-z)]
        solution=solve_ivp(derivative,(0,50),y,rtol=1e-10,atol=1e-12,method='DOP853')
        assert solution.success and abs(solution.y[0]).max()<3
        y=solution.y[:,-1]
        rows.append(y[[0,2]])
    return np.array(rows)

heads=np.array([head(f) for f in (0,170,220,280)])
contacts=np.array([contact(k,f) for k,f in [(0,0),(1400,0),(1400,220),(1400,440)]])
folds=np.array([sweep(g) for g in (0,.5)])
bank=np.loadtxt('probe.txt').reshape(3,256,2)
np.savez_compressed('targets.npz',heads=heads,contacts=contacts,folds=folds,bank=bank)
print('energies',.001*((heads[:,-2]*w)**2+heads[:,-1]**2))
print('work',contacts[:,-1])
print('switches',[np.where(np.diff(np.sign(x[:,0])))[0]+1 for x in folds])
print('feedback',abs(bank).max(axis=1), np.linalg.norm(bank[0,:,1]-bank[2,:,1])/np.linalg.norm(bank[2,:,1]))
