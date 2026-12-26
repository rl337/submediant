"""Measure the position heard by the compiled guitar modes and compare course pairs."""
from math import acos, pi, sin
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.guitar_candidate import GuitarPhysicsModel

FIXTURES = Path(__file__).resolve().parents[1]/'fixtures'/'filters'


def inferred_fraction(model, fret, modes):
    # For a triangular initial displacement, A2/A1 = cos(pi*p)/2.
    shape = []
    stretch = 2**(fret/12) if model.scale else 1.
    for n, mode in enumerate(modes[:2], 1):
        q = model.pickup_fraction*stretch
        width = model.pickup_width*stretch
        pickup = sin(pi*n*q)*np.sinc(n*width/2)
        omega = 2*pi*mode.frequency_hz
        shape.append(mode.velocity_coefficient / ((omega+mode.gamma**2/omega)*pickup))
    return acos(2*shape[1]/shape[0])/pi


def measure_coordinates(raw):
    points = np.loadtxt(raw.splitlines())
    require(points.ndim == 2 and points.shape[1] == 7 and np.isfinite(points).all(), 'Invalid coordinates')
    length_error = tuning_error = 0.
    for course, fret, mm, hz, scale, length, actual in points:
        require(course.is_integer() and 1 <= course <= 6 and fret.is_integer(), 'Invalid course or fret')
        pitch = GuitarPhysicsModel().tuning[int(course)-1]
        tuning_error = max(tuning_error, abs(hz-440*2**((pitch-69)/12)))
        length_error = max(length_error, abs(scale-.650), abs(length-.650/2**(fret/12)),
                           abs(actual-min(mm/1000, length/2)))
    require(tuning_error <= .01 and length_error <= 1e-10, 'Invalid reference geometry')
    return points, length_error, tuning_error
