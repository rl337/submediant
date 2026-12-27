"""Independent synthetic references. Run from this directory."""
import json
from itertools import product
from math import asinh, hypot, sqrt, tau

import numpy as np


def pickup(a,b):
    x = np.sin(tau*np.outer([211,293], np.arange(24000)/24000))*np.array([[a],[b]])
    def charge(z):
        return sum(z**k for k in range(1,41))
    return [(2*abs(np.fft.rfft(w)[[211,293,82,504,422,586]])/24000).tolist()
            for w in (charge(x).sum(axis=0), charge(x.sum(axis=0)))]


def reed(p):
    gap, width, length, area = 50e-6, .0024, .015, 12e-6
    x = -250e-6 + area*p/100
    end = hypot(x,gap)
    integral = gap**2*asinh(x/gap)/x
    opening = (width+length)*end + length*integral
    derivative = (width+length)*x/end + length*(gap**2/end-integral)/x
    speed = sqrt(2*p/1.2)
    w = tau*280
    bottom = np.poly1d([1.,w/40,w*w])
    top = bottom*(opening/(1.2*speed)) + np.poly1d([area, speed*derivative])*(w*w*area/100)
    return top,bottom


def slot(r,f):
    s = 1j*tau*f
    a,b = reed(600)
    load = 1/(5e-10*s + 1/(r+s*1200))
    flow = 1/(b(s)/a(s)+load)
    pressure = flow*load
    return [[z.real,z.imag] for z in (flow, pressure, pressure/(r+s*1200))]


def cell(l,c):
    s = 1j*tau*240
    a,b = reed(600)
    lag = np.angle(l*s+1/(a(s)/b(s)+s*c),deg=True)
    growth = []
    for p in range(10,1001,10):
        a,b = reed(p)
        roots = (b + np.poly1d([l,0])*(a + np.poly1d([c,0])*b)).r
        pole = min(roots, key=lambda z: abs(z.imag-tau*280))
        growth.append(max(pole.real,0))
    return [lag]+[20+10*int(np.searchsorted(np.cumsum((np.array(growth[:-1])+growth[1:])*.5)*t/99,1))
                  for t in (.4,2)]


print(json.dumps(dict(pickup=[pickup(.15,.1),pickup(.1,.2)],
                      slot=[slot(*x) for x in product((2e6,4e6),(140,260,350,560))],
                      cell=[cell(*x) for x in product((1800,3000),(7e-12,56e-12))]), indent=2))
