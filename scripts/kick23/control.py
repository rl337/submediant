"""Independent adaptive force balances. Write all metrics before intervention."""
import json
import numpy as np
from scipy.integrate import solve_ivp
from math import pi, sin
from itertools import product

def solve(rhs, initial, n):
    grid = np.arange(n)/24000
    sol = solve_ivp(rhs,(0,n/24000), initial,method='DOP853',max_step=1/30000,
                    t_eval=grid,rtol=2e-10,atol=1e-13)
    assert sol.success and np.isfinite(sol.y).all()
    return sol.y

def change(v, offset, count):
    return 10*np.log10(np.mean(v[-count:]**2)/np.mean(v[offset:offset+count]**2))

def kick(offset, area, pillow):
    def rhs(t,x):
        b,u,v,pressure,db,du,dv=x
        pad=30000*max(0,b-u)
        return (db,du,dv,3000*(du-dv)-343*area/.24*pressure,
                (1000*(offset-b)-pad)/.05,
                (pad-pressure)/.04-(2*pi*65)**2*u-2*(6+pillow)*du,
                pressure/.04-(2*pi*89)**2*v-12*dv)
    b,u,v,p,db,du,dv=solve(rhs,[0,0,0,0,1,0,0],1920)
    contact=b>u
    return [int(np.sum(np.diff(contact.astype(int))>0)),contact.mean(),change(du,120,480),change(dv,120,480)]

def snare(speed,f):
    def rhs(t,x):
        h,w,v,s=x
        contact=4000*max(0,h-w-25e-6) if f else 0
        return (v,s,-(2*pi*180)**2*h-24*v-contact/.03,
                contact/.002-(2*pi*f)**2*w-24*s)
    h,w,v,s=solve(rhs,[0,0,speed,0],960)
    return [float(np.mean(h-w>25e-6)) if f else 0., change(v,0,240)]

def work(duration, port):
    def rhs(t,x):
        r,s,v,w,_,_=x
        force=.01*pi/(2*duration)*sin(pi*t/duration) if t < duration else 0.
        rim,shell=(force,0.) if port==0 else (0.,force)
        return v,w,(rim+6000*(s-r))/.02-24*v-(2*pi*420)**2*r, (shell+6000*(r-s))/.06-24*w-(2*pi*210)**2*s,rim*v,shell*w
    return solve(rhs,[0]*6,240)[-2:,-1].tolist()

print(json.dumps(dict(kick=[kick(*a) for a in product((-.005,.005),(0,.01),(0,20))],
                      snare=[snare(*a) for a in product((.15,.9),(0,230,350))],
                      work=[work(*a) for a in product((.001,.008),(0,1))]),indent=2))
