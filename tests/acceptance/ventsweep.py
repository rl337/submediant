"""Compare passive impedance on an independent OpenWInD grid."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.hole_network import VentedBore
from submediant.wind_acoustics import AirProperties, BoreSection, BoreSolver, Cylinder, SidePort


def reference():
    raw = (Path(__file__).parents[1]/'fixtures/ventsweep/impedance.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            '4a0225ccf932524d9713a05bca6782b49cff7374a05639640a2a8a114e9be0d0',
            'Changed fingering reference')
    return json.loads(raw)


def extrema(z):
    magnitude = abs(z)
    result = []
    for sign in (1, -1):
        x = sign*magnitude
        indices = np.flatnonzero((x[1:-1] > x[:-2]) & (x[1:-1] > x[2:]))[:3]+1
        require(len(indices) == 3, 'Missing impedance extrema')
        result.extend(indices)
    return np.array(result)


def geometry(name):
    opened = {'shut': (False, False), 'distal': (False, True),
              'both': (True, True), 'cross': (True, False)}[name]
    return Cylinder(.54, .0075), ((.28, SidePort(Cylinder(.006, .003), opened[0])),
                                (.395, SidePort(Cylinder(.007, .004), opened[1])))


def ideal(bore: BoreSolver, air: AirProperties, tube, holes, grid):
    # Preserve dimensionless wavenumber and normalize the default-air solution.
    ratio = bore.air.speed_m_s/air.speed_m_s
    sites = [0., *(x for x, _ in holes), tube.length_m]
    sections = [BoreSection(Cylinder(length, tube.radius_m), port)
                for length, port in zip(np.diff(sites), [None, *(h for _, h in holes)], strict=True)]
    zc = bore.characteristic(tube)
    kr = 2j*np.pi*grid*tube.radius_m/air.speed_m_s
    foot = zc*kr/(1/.6133+.25*kr/.6133**2)
    return np.array([bore.impedance(sections, f*ratio, load)
                     for f, load in zip(grid, foot, strict=True)])*(air.density_kg_m3/bore.air.density_kg_m3/ratio)


OBSERVATIONS = {'openwind_sweep': ('baseline_hz', 'error_hz', 'relative', 'improved')}


class VentsweepActions:
    def __init__(self, bore: BoreSolver, vents: VentedBore):
        self.bore, self.vents = bore, vents

    def openwind_sweep(self, *, fingering: str):
        saved = reference()
        air = AirProperties(*saved['air'])
        tube, holes = geometry(fingering)
        grid = np.arange(60.125, 2200.2, .5)
        frequency, real, imag = np.array(saved[fingering]).T
        old = ideal(self.bore, air, tube, holes, grid)
        z = self.vents.impedance(tube, air, grid, holes)
        require(z.shape == grid.shape and np.isfinite(z).all(), 'Invalid pressure trace')
        before = max(abs(grid[extrema(old)]-frequency))
        after = max(abs(grid[extrema(z)]-frequency))
        error = max(abs(z[np.searchsorted(grid, frequency)]/(real+1j*imag)-1))
        return dict(baseline_hz=before, error_hz=after, relative=error, improved=int(after < before))
