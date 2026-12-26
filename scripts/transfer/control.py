import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.integrate import quad

root = Path('tests/fixtures/transfers')
modes = np.arange(1,25)
basis = np.sin(2*np.pi*100*modes[:,None]*np.arange(8192)/8192)
def measure(x, width):
    coefficients = [quad(lambda z: np.sin(n*np.pi*z), x-width/2, x+width/2)[0]/width for n in modes]
    wave = ((1+.2*np.cos(modes))/np.sqrt(modes)*coefficients) @ basis
    return (basis @ wave / 4096).tolist()

spectra = [[x,w,measure(x,w)] for x,w in [(.25,.02),(.2,.04),(.317,.03)]]
rows = []
for k,t,g,s in product([800,3200],[50,90],[.003,.005],[-.5,.5]):
    pick = np.array([.8,.6,0.])
    strain = np.array([[1,0,-1],[0,1,-s]])
    hessian = k*np.outer(pick,pick)+4*t/.64*strain.T@strain+np.diag([0.,0.,1250.])
    x,y,b = np.linalg.solve(hessian,k*.001*pick)
    force = k*(.001-.8*x-.6*y)
    def grad(z): return .002**2/(.002**2+z*z)**1.5
    flux = quad(lambda z: grad(z)-grad(z+.01), g-x,g)[0]
    rows.append([k,t,g,s,force,x,y,b,s*b,flux])
(root/'targets.json').write_text(json.dumps([spectra,rows],indent=2)+'\n')
