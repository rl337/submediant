"""Independent DOP853 and continuous-time modal references for unison probes."""
import json
from math import pi, tau
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm

def oracle(hz, extra='none', grid=0, disconnected=False):
    shape = np.array([.36,.39,.42])
    if grid:
        nodes = np.linspace(0.,1.,grid+1)
        U = np.column_stack([np.interp(shape, nodes, np.sin(n*pi*nodes)) for n in (1,2)])
    else:
        U = np.sin(pi*np.outer(shape, [1,2]))
    f = hz*np.array([.998,1.,1.002])
    if extra == 'none':
        modes = [(3.,f,3.,900.)]
    elif extra == 'lateral':
        modes = [(3.,f,3.,900.), (3.,f*1.01,2.,270.)]
    else:
        modes = [(3.,f,3.,900.), (1.,f*3.7,8.,600.)]
    size = 3*len(modes)+2
    def acceleration(q,v):
        board = -(tau*np.array([207.,331.]))**2*q[-2:]-np.array([30,50])*v[-2:]
        out = np.zeros(size)
        for i,(m,freq,loss,k) in enumerate(modes):
            idx=slice(3*i,3*i+3)
            force = (U@q[-2:]-q[idx])*(0. if disconnected else k)
            out[idx] = -(tau*freq)**2*q[idx]-loss*v[idx]+force/(m*.001)
            board -= U.T@force/.020
        out[-2:]=board
        return out
    def free(x):
        return np.r_[x[size:], acceleration(x[:size],x[size:])]
    A = np.array([free(u) for u in np.eye(2*size)]).T
    return A,f, U

def contact(hz,shift=False,unlinked=False,tol=1e-11):
    A,fs,U = oracle(hz,disconnected=unlinked)
    m = .014-.01*np.log2(hz/27.5)/7.25
    def force(y):
        forces = 2e9/3*np.maximum(y[10]-y[:3]-np.array([0.,15e-6,30e-6]),0.)**2.3
        if shift: forces[0]=0
        return forces
    def strike(t,y):
        out=np.zeros_like(y)
        F=force(y)
        out[:10]=A@y[:10]
        out[5:8]+=F/.003
        out[10:12]=[y[11],-F.sum()/m]
        out[12:15]=F
        out[15] = 0. if unlinked else y[5]*900*(U[0]@y[3:5]-y[0])
        return out
    def impact(x):
        r=solve_ivp(strike,(0,.008),np.r_[x,-.001,2.,0.,0.,0.,0.],method='DOP853',
                    max_step=1/96000,rtol=tol,atol=tol*1e-4)
        assert r.success
        y=r.y[:,-1]
        assert y[11]<0 and force(y).sum()==0
        return y
    y=impact(np.zeros(10))
    data=[dict(frame=0,hz=hz,shift=shift,unlinked=unlinked,impulse=y[12:15].tolist(),work=y[15])]
    if not shift:
        frames = np.arange(1440,2161)
        lam,w = np.linalg.eig(A)
        states = ((np.exp(np.outer(frames/24000-.008,lam))*np.linalg.solve(w,y[:10]))@w.T).real
        speed = states[:,5:8].mean(axis=1)
        for i in (speed.argmax(),speed.argmin()):
            z=impact(expm(A*(frames[i]/24000-.008))@y[:10])
            data.append(dict(frame=int(frames[i]),speed=speed[i],impulse=z[12:15].tolist()))
    return data

def support(extra,grid,unlinked=False):
    A,fs,U=oracle(220,extra,grid,unlinked)
    n=len(A)//2
    lam,w=np.linalg.eig(A)
    # Average windows on the audio grid. Integrate receiver loss on a finer grid.
    t=np.arange(38401)/96000
    path=((np.exp(np.outer(t,lam))*np.linalg.solve(w,np.eye(2*n)[n+1]))@w.T).real
    v=path[:,n:n+3]
    E=.0015*(v*v+(tau*fs*path[:,:3])**2)
    s=E[::4].sum(axis=1)
    decay=np.log(s[2400:2880].mean()/s[9120:9600].mean())/.28
    work=E[-1,0]+.009*np.trapezoid(v[:,0]**2,dx=1/96000)
    return dict(extra=extra,grid=grid,disconnected=unlinked,work=work,decay=decay)

def measure(tol):
    return [contact(h,tol=tol) for h in (110,220,440)]+[contact(220,True,b,tol) for b in (False,True)]

a,b=measure(1e-9),measure(1e-11)
delta=max(np.max(abs(np.array(x['impulse'])-y['impulse'])) for g,h in zip(a,b)
          for x,y in zip(g,h) if x['frame']==y['frame'])
assert [[row['frame'] for row in group] for group in a]==[[row['frame'] for row in group] for group in b]
print(json.dumps(dict(change=delta,contacts=b,support=[support('none',0),support('lateral',0),
      support('duplex',0),support('none',4),support('none',16),support('none',0,True)]),indent=2))
