"""Independent rotating-frame, impedance and envelope controls."""
from math import cos, pi, sin, sqrt, tau

import numpy as np
from scipy.integrate import solve_ivp
from scipy.signal import find_peaks

from submediant.component_model import require


def fan_reference(shaft):
    def derivative(t, state):
        x, y = state
        g = 10+6*cos(2*tau*shaft*t)
        return 1-6*x-g*y, g*x-70*y

    sample = np.arange(512)/512
    response = solve_ivp(derivative, (0., 4.), (0., 0.), method='DOP853',
                         rtol=1e-11, atol=1e-13, t_eval=3+sample)
    require(response.success, 'Unresolved aperture reference')
    return sample, response.y


def modulation(bar, tube, shaft):
    frequency = 2*shaft
    static_bar = 1/(6+100/70)
    static_tube = static_bar*10/70
    side = np.fft.fft(tube)/len(tube)
    carrier = abs(side[0])
    phase = tau*frequency*np.arange(len(tube))/len(tube)
    gain = (side[0].real+2*(side[frequency]*np.exp(1j*phase)).real)/static_tube
    residual = np.fft.fft(tube-static_tube*gain)/len(tube)
    return (max(abs(residual[[0, frequency, -frequency]]))/carrier,
            np.sqrt(np.mean(abs(bar/static_bar-1)**2)), abs(residual[2*frequency])/carrier)


def cavity_reference(litres, support):
    # Scalar frequency response and residues of the characteristic polynomial.
    f = 261.6256
    length = .020+1.5*sqrt(.0006/pi)
    box = 343/tau*sqrt(.0006/(litres*.001*length))
    pole = -.02*tau*box+1j*tau*(box-f)
    g = .006*pi*f
    mobility = abs(1/(support-g*g/pole))/.04
    p, q = np.roots([1., support-pole, g*g-support*pole])
    t = np.array([.5, 1.5])
    air = g*(np.exp(p*t)-np.exp(q*t))/(p-q)
    return box, mobility, np.log(abs(air[0]/air[1]))


def tube_cases():
    for i, hz in enumerate((260, 390, 520)):
        deviations = np.array([.01, -.02, .03, -.01])*(-1)**i
        yield hz, hz*(.21+i*.01), hz*(np.arange(2, 6)+deviations)


def depth(angle):
    return abs(cos(angle)-sin(angle))/(cos(angle)+sin(angle))
