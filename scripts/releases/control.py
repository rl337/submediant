import numpy as np
from submediant.string_release import BridgeResponse

rate = 48000
t = np.arange(960)/rate
w = np.sqrt((2*np.pi*220)**2-25**2)
green = np.exp(-25*t)*(np.cos(w*t)-25/w*np.sin(w*t))/.02
for n, peak in [(96, 1.), (144, 1.3)]:
    for board, nail in [(0,0), (1,0), (0,1), (1,1)]:
        force = np.zeros(t.size)
        force[:n] = peak*np.sin(np.pi*np.arange(n)/n)
        force[n:n+24] -= board*0.0001*rate/24
        force[n:n+2] += nail*.00004*rate/2
        v = np.convolve(green, force)[:t.size]/rate
        observed = BridgeResponse(force, v, rate)
        assert abs(observed.impulse_ns - (peak/np.tan(np.pi/(2*n))/rate-board*.0001+nail*.00004)) < 1e-13
        print(n, board, nail, observed.impulse_ns, observed.centroid_hz)
