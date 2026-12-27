import numpy as np

def load(name):
    a,b=np.split(np.loadtxt(name, delimiter=',').T,2)
    return np.ascontiguousarray(a+1j*b)

np.savez_compressed('acmt.npz', sweeps=load('sweeps'),
                    local=np.stack([load(f'local{x}') for x in (30,120,70,95)]))
