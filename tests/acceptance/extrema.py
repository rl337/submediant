"""Independent continuous frequency targets for isolated resonances."""
from itertools import product

import numpy as np

from submediant.wind_valve import ResonancePeaks


def spectra(spacing, dip, tube):
    settings = (.003, .01, .03) if tube else (60., 600., 3000.)
    for center, offset, load in product((212.73, 937.08), (-.41, .17, .33), settings):
        hz = center+spacing*(np.arange(-3, 4)-offset)
        if tube:
            phase = (np.pi if dip else np.pi/2)*hz/center
            c, s = np.cos(phase), 1j*np.sin(phase)
            z = (load*c+s)/(c+load*s)
        else:
            series = 1+1j*load*(hz/center-center/hz)
            z = series if dip else 1/series
        yield center, hz[0], z


def baseline(peaks, z, first, spacing, dip):
    return peaks.estimate(1/z if dip else z, first, spacing, 1)[0]
