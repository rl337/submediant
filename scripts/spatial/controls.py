"""Independent finite differences, delays, static RB01 and external NESS captures."""
from pathlib import Path
from math import tau
import numpy as np
from scipy.optimize import brentq
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from submediant.luthier_ribbon import FlexibleRibbon


def wire():
    old = np.zeros((31, 2))
    state = old.copy()
    samples = []
    for frame in range(512):
        lap = np.diff(np.pad(state, ((1, 1), (0, 0))), n=2, axis=0)
        velocity = (state[7, 1]-old[7, 1])*48000
        normal = .35*min(1., (frame+1)/60)
        force = normal*np.array([1., .3*np.tanh((.2-velocity)/.1)])
        old, state = state, 2*state-old+.16*lap
        state[7] += force/(.0001*48000**2)
        samples.append(state[19])
    return samples


def laplace(grid):
    return sum(np.diff(np.pad(grid, 1), n=2, axis=i).take(range(1, 10), axis=1-i)
               for i in range(2))


def plate(speed, stretch=1e4, air=.012):
    state = np.zeros((9, 9))
    old = state.copy()
    old[4, 4] = -speed/48000
    samples = []
    for _ in range(512):
        lap = laplace(state)
        slope = sum((np.diff(np.pad(state, 1), axis=i)**2).sum() for i in range(2))
        drive = -.001*laplace(lap) + stretch*slope*lap - air*state.mean()
        old, state = state, 2*state-old+drive
        samples.append(state[2, 4])
    return samples


def pitch(hz, beta, minimum):
    delays = np.maximum(minimum, np.array([beta, 1-beta])*(48000/hz-4))
    def closure(f):
        z = np.exp(-1j*tau*f/48000)
        h = z**2/(1-.6*z)
        for length in delays:
            n = int(length)
            h *= z**n*(1+(length-n)*(z-1))
        return h.imag
    return brentq(closure, hz*.85, hz*1.15)


def mismatch(a, b):
    return np.linalg.norm(np.subtract(a, b))/np.linalg.norm(a)


if __name__ == '__main__':
    import sys
    folder = Path('tests/fixtures/spatial')
    pair = np.loadtxt(sys.argv[1]).reshape(3, 384, 3)
    print('pair', np.linalg.norm(pair, axis=1), [mismatch(row[:,0], pair[0,:,0]) for row in pair[1:]])
    estimates = [[[pitch(hz, beta, m) for m in [0,2]] for beta in [.003,.024,.127]]
                 for hz in [200,600]]
    print('pitch', estimates)
    ribbon = get_injector(AcceptanceConfig()).inject(FlexibleRibbon)
    for rate in [40,60]:
        gaps = .0015*np.sin(tau*rate*np.arange(24000//rate)/24000)
        forces = np.array([ribbon.distribute(1., [g,-g], [4000.,4000.]) for g in gaps])
        print('static transitions', np.nonzero(np.diff(forces>0, axis=0))[0]+1)
    for speed in [1., 2.]:
        print('plate changes', mismatch(plate(speed),plate(speed, air=0)),
              mismatch(plate(speed),plate(speed, stretch=0)))
    np.savez(folder/'observations.npz', wire=wire(), plate=[plate(1.),plate(2.)],
             network=pair, pitch=estimates)
