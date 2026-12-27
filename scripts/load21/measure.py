"""Run from the repository with PYTHONPATH=src:tests after compiling bank.cpp."""
from subprocess import check_output
from io import BytesIO
import sys
import numpy as np
from acceptance.loading import branches, capture, eliminate, pole_reference, relative, tau

bank = np.loadtxt(BytesIO(check_output([sys.argv[1]])))
np.testing.assert_allclose(bank, np.load('tests/fixtures/loading/bank.npy'), atol=1e-6)
for f in range(200,241,5):
 _,g,r=pole_reference(f)
 print(f,round(g,5),np.round(r.imag/tau,5),np.round(-r.real,5))
for long in [False,True]:
 a,b,c=[np.array([eliminate(hz,branches(long,i))[0] for hz in (210,220,230)]) for i in (None,0,1)]
 print(long,relative(c,b),relative(b,a))
for a,b,c in capture()[1]:
 print(relative(b[768:],a[768:]),relative(c[768:],a[256:1024]),relative(c[768:],a[768:]))
