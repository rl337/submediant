"""External Voc observations and independent pressure and delay controls."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.linalg import expm

from submediant.component_model import require


def pocket_energy(area):
    # Two equal half-compliances joined through a finite conductance.
    system = np.array([[-4050., 4000., 50.], [4000., -4000.-1000.*area, 0.],
                       [0., 0., 0.]])
    return expm(.04*system)[1, 2]**2


def sweep_control(hz):
    frames = np.arange(48000)
    phase = 2*np.pi*hz/24000
    delay = 12+2.3*np.sin(2*np.pi*frames/2400)
    wave = np.sin(phase*frames)
    perfect = .5*(np.sin(phase*(frames-delay))+np.sin(phase*(frames-delay-6)))
    return wave, delay, perfect


def power(signal):
    return np.mean(signal[-24000:]**2)


def spurs(signal):
    spectrum = np.fft.rfft(signal[-24000:])/24000
    unwanted = np.abs(np.arange(spectrum.size)-1000) > 200
    return np.sum(np.abs(spectrum[unwanted])**2)


def voc_targets():
    fixture = Path(__file__).parents[1]/'fixtures/tracts/voc_release.txt'
    require(sha256(fixture.read_bytes()).hexdigest() ==
            '88c6db5f5ccc60d319ce10558d253d27e8bb93d4f78c1ed0ad0cd8f6b1448e7a',
            'Voc reference changed')
    return np.loadtxt(fixture)


def history_control():
    return np.array([[36, 1.18, .05], [36, .86, .09], [36, .54, .13],
                     [36, .22, .17], [36, 0., .21], [36, 0., .25],
                     [36, .16, .234], [36, .32, .218], [36, .48, .202]])
