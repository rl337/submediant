"""Modal pole identification and continuous pinned-string targets."""
from math import pi, tau

import numpy as np

from submediant.bow_update import BowDrive, ModalBow, TensionString
from submediant.component_model import require


def observed(displacement, clock):
    readings = []
    for q in displacement.T:
        left = np.column_stack((q[1:-1], q[:-2]))
        coeff, _, rank, _ = np.linalg.lstsq(left, q[2:], rcond=None)
        roots = np.roots([1., -coeff[0], -coeff[1]])
        require(rank == 2 and roots[0].imag > 0, 'Missing oscillatory mode')
        readings.append((np.angle(roots[0])*clock/tau, -clock*np.log(abs(roots[0]))))
    return np.array(readings).T


def target(modulus, loss):
    n = np.arange(1., 9.)
    radius, density = .000375, 3757.5
    mu = density*pi*radius**2
    base = n*np.sqrt(153/mu)/(2*.69)
    drag = 1.225/(density*radius)*(1.619e-5/radius+np.sqrt(4*pi*1.619e-5*base))
    decay = drag+loss/2
    inharmonicity = modulus*pi**3*radius**4/(4*153*.69**2)
    pitch = np.sqrt(base**2*(1+inharmonicity*n**2)-(decay/tau)**2)
    return np.array([pitch, decay])
