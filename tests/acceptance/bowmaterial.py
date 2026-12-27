"""Modal pole identification and continuous pinned-string targets."""
from math import pi, tau

import numpy as np

from submediant.bow_update import BowDrive, BowMaterial, ModalBow, TensionString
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


OBSERVATIONS = {
    'release_poles': ('coarse', 'fine', 'refinement', 'decay', 'fundamental', 'eighth',
                      'loss_error', 'loss_pitch', 'stiff_decay'),
}


class BowmaterialActions:
    def __init__(self, material: BowMaterial, solver: ModalBow):
        self.material, self.solver = material, solver

    def release_poles(self):
        wire = TensionString(.69, 3757.5, .000375, 153.)
        pitch, decay, first, eighth, loss_error, loss_pitch, stiff_decay = [], [], [], [], [], [], []
        for clock in (192000, 384000):
            readings = {}
            errors = []
            for young in (0., 180e9):
                for loss in (0., 8.):
                    w, d = self.material.spectrum(wire, 1900., young, loss)
                    contact = wire.projection(.13, 8)
                    stroke = self.solver.motion(w, d, contact, BowDrive(.085, 2., 100.),
                                                clock, clock//125)
                    free = self.solver.motion(w, d, contact, BowDrive(.085, 0., 100.),
                                              clock, clock//100, initial=stroke[-1])
                    poles = observed(free[:, :8], clock)
                    readings[young, loss] = poles
                    difference = abs(poles-target(young, loss))
                    errors.append(max(difference[0]))
                    decay.append(max(difference[1]))
                shift = readings[young, 8.]-readings[young, 0.]
                loss_error.append(max(abs(shift[1]-4)))
                loss_pitch.append(max(abs(shift[0])))
            for loss in (0., 8.):
                drift = readings[180e9, loss]-readings[0., loss]
                first.append(abs(drift[0, 0]))
                eighth.append(drift[0, -1])
                stiff_decay.append(max(abs(drift[1])))
            pitch.append(max(errors))
        return dict(coarse=pitch[0], fine=pitch[1], refinement=pitch[0]/pitch[1],
                    decay=max(decay), fundamental=max(first), eighth=min(eighth),
                    loss_error=max(loss_error), loss_pitch=max(loss_pitch), stiff_decay=max(stiff_decay))
