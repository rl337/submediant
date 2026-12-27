"""Uneliminated equations and window observations for bowed string contact."""
from math import pi, sqrt, tau

import numpy as np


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
