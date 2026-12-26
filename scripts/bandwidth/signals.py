import numpy as np


def signals(seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    x = rng.integers(-16384, 16384, 2048, dtype=np.int32).astype(np.float32) / 32768
    x[1024:] /= 1024
    smear = x.copy()
    smear[:1024] = (x[:1024] + np.r_[np.float32(0), x[:1023]]) / 2
    tail = x.copy()
    tail[1024:] /= 2
    return x, (smear, tail, -x)
