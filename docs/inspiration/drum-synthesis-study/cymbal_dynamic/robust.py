import contextlib, io, itertools
with contextlib.redirect_stdout(io.StringIO()): import compare as c
import numpy as np
from pathlib import Path
for loc in [c.root,Path('oh')]:
 for key in ['ride','crash']:
  a,b=[[c.compute(p) for p in sorted(loc.glob(f'{key}_vl{layer}_rr*.wav'))] for layer in [1,3]]
  print(loc.name,key)
  for name,j in [('slopes',2),('tail',3)]:
   delta=np.array([y[j]-x[j] for x,y in itertools.product(a,b)])
   print(name,'all soft-hard pair deltas min',delta.min(axis=0).round(1),'max',delta.max(axis=0).round(1),'positive count',(delta>0).sum(axis=0))
