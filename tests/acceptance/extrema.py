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


OBSERVATIONS = {'resonator_grid': ('error_hz', 'ratio', 'scale_hz', 'cases')}


class ExtremaActions:
    def __init__(self, peaks: ResonancePeaks):
        self.peaks = peaks

    def resonator_grid(self, *, tube: bool):
        groups = [self.errors(step, dip, tube)
                  for step, dip in product((.5, .25, .125), (False, True))]
        error, ratio, change, cases = zip(*groups)
        return dict(error_hz=max(error), ratio=max(ratio), scale_hz=max(change), cases=sum(cases))

    def errors(self, spacing, dip, tube):
        old, new, scale = [], [], []
        for center, first, z in spectra(spacing, dip, tube):
            old.append(abs(baseline(self.peaks, z, first, spacing, dip)-center))
            estimate = self.peaks.extrema(z, first, spacing, 1, dip=dip)[0]
            changed = self.peaks.extrema((2e4-3e4j)*z, first, spacing, 1, dip=dip)[0]
            new.append(abs(estimate-center))
            scale.append(abs(estimate-changed))
        return max(new), max(new)/max(old), max(scale), len(old)
