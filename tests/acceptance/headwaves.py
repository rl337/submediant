"""Independent membrane and plate controls, before response changes."""
import json
from hashlib import sha256
from math import acos, exp, pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.special import jn_zeros

from submediant.component_model import require


def grid_control(nx, ny, m, n):
    x = np.sin(pi*m*np.arange(nx+1)/nx)
    y = np.sin(pi*n*np.arange(ny+1)/ny)
    field = np.outer(x, y)
    interior = field[1:-1, 1:-1]
    # One time step with zero initial velocity.
    next_field = .25*(field[2:, 1:-1]+field[:-2, 1:-1]+field[1:-1, 2:]+field[1:-1, :-2])
    return acos(np.sum(interior*next_field)/np.sum(interior**2))*sqrt(2)*50*nx/.3/tau


def plate_control(m, n, density):
    wave = pi*sqrt((m/.3)**2+(n/.24)**2)
    # Potential-flow vertical and horizontal kinetic energies on both faces.
    added = 2*density*quad(lambda z: 2*exp(-2*wave*z), 0, np.inf)[0]
    return wave**2*sqrt(5/(1.8+added))/tau


def all_modes(thickness, tension, modulus, limit, extent):
    indices = np.arange(1, extent+1)
    square = (indices[:, None]/.3)**2+(indices[None, :]/.24)**2
    membrane = tension*square/(4*900*thickness)
    plate = modulus*thickness**2*pi**2*square**2/(48*900*(1-.3**2))
    hz = np.sqrt(membrane+plate)
    return {(int(i+1), int(j+1)): hz[i, j] for i, j in zip(*np.where(hz < limit))}


def sweep_reference():
    first, second = 3288, 2184
    u, v = np.arange(first)/24000, np.arange(second)/24000
    cycles = np.r_[100*u+57*u*u/(2*.137), .137*128.5+157*v-38*v*v/(2*.091)]
    return first, cycles
