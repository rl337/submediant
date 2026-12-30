"""Independent characteristics integrated by method of steps, SI units."""
from pathlib import Path
import sys,json
import numpy as np
from math import pi
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

def launch(hz, speed, tol):
    # At the strike, integrate velocity using signed images of accumulated
    # force impulse. State is hammer position, total impulse and Fourier integrals.
    mass=.008
    c=2*hz
    mobility=1/(2*.008*c)
    spacing=.26/c
    modes=np.arange(17,33)
    omega=2*pi*hz*modes
    paths=[]
    for image in range(-2,3):
        if image: paths.append((abs(2*image)/c,1))
        paths.append((abs(2*image-.26)/c,-1))
    past=[]
    def compression(t,y):
        motion=y[1]
        for lag,sign in paths:
            if t>lag:
                s=t-lag
                motion+=sign*past[min(len(past)-1,int(s/spacing))](s)[1]
        return y[0]-mobility*motion
    def rhs(t,y):
        f=2e9*max(compression(t,y),0.)**2.3
        return np.r_[speed-y[1]/mass,f,f*np.cos(t*omega),f*np.sin(t*omega)]
    compression.direction=-1
    compression.terminal=True
    y=np.zeros(34)
    for i in range(10):
        r=solve_ivp(rhs,(i*spacing,min(.008,(i+1)*spacing)),y,method='DOP853',dense_output=True,
                    rtol=tol,atol=tol*1e-6,max_step=1/96000,events=compression)
        assert r.success
        past.append(r.sol)
        y=r.y[:,-1]
        if r.status==1:
            velocity=speed-y[1]/mass
            work=.5*mass*(speed**2-velocity**2)
            high=((y[2:18]**2+y[18:]**2)*np.sin(pi*modes*.13)**2).sum()/.008
            return dict(speed=speed,work=work,upper=high/work,release=r.t[-1],velocity=velocity)
        if r.t[-1]>=.008:break
    raise ValueError('No first release')

def reference():
    for hz in (82,131):
        speed=brentq(lambda v:launch(hz,v,1e-8)['work']-.005,.1,5.,xtol=1e-11)
        print(json.dumps([hz,launch(hz,speed,1e-8),launch(hz,speed,1e-10)]),flush=True)

if __name__=='__main__':reference()
