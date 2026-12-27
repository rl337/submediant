"""Controls for ringing bodies, moving grips and aperture loss."""
from hashlib import sha256
import json
from math import exp, pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.integrate import quad


def grip_control(time, loss):
    return np.array([energy*exp(-2*loss*quad(
        lambda t: (a+(b-a)*t/.08)**2, 0., time)[0])
        for energy, a, b in zip((1., .7, .4), (1., .2, -.3), (.1, .4, .9))])


def roof_control(volume):
    # Squared angular frequency roots from trace and determinant.
    roof = (520*tau)**2
    air = 141120/volume
    plug = air*.0002**2/.00007
    return np.sqrt(np.sort(np.roots([1., -(roof+plug+air*.003**2/.005), roof*plug])))/tau


def cover_control(cover):
    cutoff = 400*2**(5.49*(1-cover)**1.5)
    ratio = np.tan(pi*5000/44100)/np.tan(pi*cutoff/44100)
    gain = (1-.5*cover)/abs(1-ratio**2+1j*ratio/(.707+1.5*cover))
    return 210*sqrt(1-.9*cover), 20*np.log10(gain)


def tine_drive():
    time = np.arange(2048)/44100
    return (sum(a*np.sin(tau*time*f) for f, a in zip((196, 1210, 4120), (.4, .2, .1)))
            * np.exp(-12*time)).astype('<f4')


def measure(trace):
    result = []
    for frames, y in zip(np.split(np.arange(2048), 4), np.split(trace, 4)):
        tones = [np.mean(y*np.exp(-1j*tau*f*frames/44100)) for f in (196, 1210, 4120)]
        result.append([np.linalg.norm(y)/sqrt(len(y)), *np.real(tones), *np.imag(tones)])
    return np.array(result)
