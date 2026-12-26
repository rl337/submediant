import sys
import numpy as np
raw = np.fromfile(sys.argv[1], '<f8').reshape(2, 3, 8192, 4)
assert np.isfinite(raw).all()
for trials in raw:
    assert np.array_equal(trials[0,:,:3], trials[1,:,:3])
    assert np.array_equal(trials[0,:,:3], trials[2,:,:3])
    print(np.linalg.norm(trials[2,:,3]-trials[0,:,3])/np.linalg.norm(trials[2,:,3]))
raw[:, :, ::16].tofile(sys.argv[2])
