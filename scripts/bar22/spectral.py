"""Independent global Rayleigh-Ritz basis. Run with unchanged thin beam."""
from math import tau
import numpy as np
from numpy.polynomial.legendre import legvander, legder, leggauss
from scipy.linalg import block_diag, eigh
from scipy.optimize import brentq
from pyiv import get_injector
from submediant.bar_geometry import UndercutShape, FreeBarSolver, BarGeometryConfig
import json

def spectrum(depth, height, order):
    nodes, weights = leggauss(82)
    cuts = [-1., -.6, .6, 1.]
    pairs = list(zip(cuts,cuts[1:]))
    x = np.concatenate([(a+b+(b-a)*nodes)/2 for a,b in pairs])
    w = np.concatenate([(b-a)*weights/2 for a,b in pairs])
    t = height*(1-depth*np.cos(np.pi*np.clip(x/.6,-1,1)/2)**2)
    b = legvander(x, order)
    db = b[:, :-1] @ legder(np.eye(order+1))
    def weighted(a, scale, c):
        return a.T @ ((w*scale)[:,None]*c)
    m = 750*block_diag(weighted(b,t,b),weighted(b,t**3/12,b))
    shear = 12e9/2.6*5/6*t
    def modes(length):
        d = 2*db/length
        cross = -weighted(d,shear,b)
        k = np.block([[weighted(d,shear,d),cross],
                      [cross.T,weighted(b,shear,b)+weighted(d,1e9*t**3,d)]])
        return np.sqrt(eigh(k,m,eigvals_only=True,subset_by_index=(2,5)))/tau
    length = brentq(lambda x:modes(x)[0]-440,.15,.75,xtol=1e-9)
    return modes(length)

thin=get_injector(BarGeometryConfig()).inject(FreeBarSolver)
data=[]
for depth in (0.,.4):
    eb=440*thin.solve(UndercutShape(depth,.6),64).ratios
    for height in (.01,.025):
        rows=[spectrum(depth,height,n) for n in (40,56)]
        data.append(dict(depth=depth,height=height,thin=eb.tolist(),spectra=np.array(rows).tolist()))
print(json.dumps(data,indent=2))
