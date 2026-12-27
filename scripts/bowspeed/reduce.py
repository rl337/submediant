import numpy as np
import json
import sys
rows=np.loadtxt(sys.argv[1]).reshape(8,4800,6)
assert np.isfinite(rows).all()
assert np.all(rows[:,:,3]==np.arange(7200,12000))
assert np.all(rows[:,:,:3]==rows[:,:1,:3])
for row in rows:
 print(json.dumps([*row[0,:3],*row[:,4:].mean(axis=0)]))
