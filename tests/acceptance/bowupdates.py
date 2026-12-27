"""Uneliminated equations and window observations for bowed string contact."""
from hashlib import sha256
import json
from math import pi, sqrt, tau
from pathlib import Path

import numpy as np

from submediant.bow_update import BowDrive, ModalBow, TensionString


def observations(displacement):
    windows = displacement.reshape(8, 256)
    phase = np.outer([220., 440., 880.], np.arange(256))*tau/48000
    z = windows@np.exp(-1j*phase.T)/256
    return np.column_stack((np.sqrt(np.mean(windows**2, axis=1)), z.real, z.imag))


def reference_terms():
    modes = np.arange(1., 17.)
    return (tau*220*modes, modes, sqrt(2/.69)*np.sin(pi*.13*modes))


def dense(speed, count):
    omega, damping, contact = reference_terms()
    n, h = len(omega), .5/48000
    eye = np.eye(n)
    linear = np.block([[eye, -h*eye], [h*np.diag(omega**2), eye]])
    state = np.zeros(2*n)
    trajectory = []
    for _ in range(count):
        velocity = state[n:]
        slip = velocity@contact-speed
        scaled = sqrt(200)*slip
        factor = 40*sqrt(200)*np.exp(.5-.5*scaled**2)
        jacobian = factor*(1-scaled**2)*np.outer(contact, contact)
        matrix = linear.copy()
        matrix[n:, n:] += h*jacobian
        rhs = 2*state-linear@state
        rhs[n:] += h*jacobian@velocity-2*h*(damping*velocity+contact*factor*slip)
        state = np.linalg.solve(matrix, rhs)
        trajectory.append(state)
    return np.array(trajectory)


def tangent_crossings(trajectory):
    slips = trajectory[:, 16:]@reference_terms()[2]-.08
    return np.flatnonzero(np.diff(np.abs(np.r_[-.08, slips]) > 1/sqrt(200)))+1


def energy_defect(trajectory, speed):
    omega, damping, contact = reference_terms()
    q, v = np.split(np.vstack((np.zeros(32), trajectory)), 2, axis=1)
    energy = .5*np.sum((q*omega)**2+v**2, axis=1)
    slip = v@contact-speed
    r = slip[:-1]
    midpoint = (v[:-1]+v[1:])/2
    force = -40*sqrt(200)*np.exp(.5-100*r*r)*(r+.5*(1-200*r*r)*np.diff(slip))
    work = (force*(midpoint@contact)-np.sum(midpoint*damping*v[:-1], axis=1))/48000
    return max(abs(np.diff(energy)-work))/max(energy)


OBSERVATIONS = {
    'compare_bow_solvers': ('error', 'work', 'events', 'mismatch'),
    'match_bow_sites': ('relative', 'held', 'unchanged'),
}


class BowupdatesActions:
    def __init__(self, solver: ModalBow):
        self.solver = solver

    def compare_bow_solvers(self):
        errors, residuals = [], []
        for speed, count in ((.04, 1), (1/sqrt(200), 1), (.1, 1), (.08, 1024)):
            target = dense(speed, count)
            trial = self.solver.motion(*reference_terms(), BowDrive(speed, 40., 100.), 48000, count)
            errors.append(np.max(abs(trial-target)))
            residuals.append(energy_defect(trial, speed))
            if count > 1:
                expected = tangent_crossings(target)
                measured = tangent_crossings(trial)
        return dict(error=max(errors), work=max(residuals), events=len(expected),
                    mismatch=len(np.setxor1d(expected, measured)))

    def match_bow_sites(self):
        raw = (Path(__file__).parents[1]/'fixtures/bowupdates/feedback.json').read_bytes()
        if sha256(raw).hexdigest() != '24577b8a7628be508c7cf94f10aec930dce691b7c58bf8486f6c177f142085dc':
            raise ValueError('Changed bow feedback reference')
        expected = np.asarray(json.loads(raw))
        wire = TensionString(.69, 3757.5, .000375, 153.)
        omega, decay = wire.spectrum(20000.)
        projection = wire.projection(.37, len(omega))
        windows = []
        for site in (.13, .215):
            motion = self.solver.motion(omega, decay, wire.projection(site, len(omega)),
                                        BowDrive(.085, 2., 100.), 48000, 2048)
            windows.append(observations(motion[:, :len(omega)]@projection))
        scale = np.linalg.norm(expected, axis=2)
        errors = np.linalg.norm(windows-expected, axis=2)/scale
        wrong = np.linalg.norm(windows[0]-expected[1], axis=1)/scale[1]
        return dict(relative=max(errors[0]), held=max(errors[1]), unchanged=max(wrong))
