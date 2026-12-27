"""Offline mixed beam elements and plate calibration. See the bar bending
study for Pajupilli, VKPlate and MAGPIE attribution and model limits.
"""
from dataclasses import dataclass
from math import tau

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.linalg import eigh
from scipy.optimize import brentq

from .bar_geometry import BarGeometryConfig, UndercutShape
from .component_model import integer, number, require
from .luthier_panel import AlignmentBindings, ModalAlignment


@dataclass(frozen=True)
class BarSection:
    shape: UndercutShape
    thickness_m: float
    modulus_pa: float
    density_kg_m3: float
    poisson: float
    shear_factor: float = 5/6

    def __post_init__(self):
        require(isinstance(self.shape, UndercutShape), 'Invalid thickness profile')
        number(self.thickness_m, .001, .2, 'bar thickness')
        number(self.modulus_pa, 1e6, 1e12, 'Young modulus')
        number(self.density_kg_m3, 1., 30000., 'density')
        number(self.poisson, -.9, .499, 'Poisson ratio')
        number(self.shear_factor, .01, 1., 'shear correction')


class ThickBar:
    """Free-free Timoshenko elements with midpoint shear to avoid locking."""

    def frequencies(self, section: BarSection, length_m: float, elements: int, *,
                    shear: bool = True, rotary: bool = True):
        integer(elements, 8, 256, 'beam subdivision')
        require(shear or rotary, 'Use the thin beam solver without shear or rotary inertia')
        require(0 < length_m < np.inf, 'Invalid length')
        h = length_m/elements
        t = section.thickness_m*section.shape.thickness((np.arange(elements)+.5)/elements)
        inertia = t**3/12
        d = np.diff(np.eye(elements+1), axis=0)/h
        avg = (np.eye(elements, elements+1)+np.eye(elements, elements+1, 1))/2

        def gram(basis, weight):
            return basis.T@(weight[:, None]*basis)

        def mass(weight):
            return section.density_kg_m3*(gram(avg, weight)+h*h/12*gram(d, weight))

        bend = section.modulus_pa*gram(d, inertia)
        translation = mass(t)
        rotation = mass(inertia) if rotary else np.zeros_like(bend)
        if not shear:
            # Enforce w' = mean rotation per element and integrate back to w.
            transform = np.vstack((np.zeros(elements+1), h*np.cumsum(avg, axis=0)))
            ones = np.ones(elements+1)
            transform -= (ones@translation@transform)/(ones@translation@ones)
            k = bend
            m = rotation+transform.T@translation@transform
            rigid = 1
        else:
            stiffness = section.shear_factor*section.modulus_pa*t/(2*(1+section.poisson))
            a = gram(d, stiffness)
            b = -d.T@(stiffness[:, None]*avg)
            c = bend+gram(avg, stiffness)
            if rotary:
                k = np.block([[a, b], [b.T, c]])
                zero = np.zeros_like(a)
                m = np.block([[translation, zero], [zero, rotation]])
            else:
                k, m = a-b@np.linalg.solve(c, b.T), translation
            rigid = 2
        values = eigh(k, m, subset_by_index=(rigid, rigid+3), eigvals_only=True)
        require(np.all(values > 0), 'Unresolved bending modes')
        return np.sqrt(values)/tau

    def tune(self, section: BarSection, fundamental_hz: float, bounds_m: tuple[float, float],
             elements: int, *, shear: bool = True, rotary: bool = True):
        require(0 < bounds_m[0] < bounds_m[1] and 0 < fundamental_hz < np.inf,
                'Invalid length bracket or tuning')

        def solve(length):
            return self.frequencies(section, length, elements, shear=shear, rotary=rotary)

        length = brentq(lambda x: solve(x)[0]-fundamental_hz, *bounds_m, xtol=1e-8)
        return length, solve(length)


class PlateScale:
    """Fit squared frequency scaling for fixed geometry and limiting supports."""

    def fit(self, nominal_hz, observed_hz, nominal_pa: float):
        x, y = np.asarray(nominal_hz, float), np.asarray(observed_hz, float)
        require(x.shape == y.shape and x.ndim == 1 and x.size and
                np.isfinite([x, y]).all() and min(x) > 0 and min(y) > 0
                and 0 < nominal_pa < np.inf, 'Invalid calibration spectra')
        return float(nominal_pa*((x*x)@(y*y))/((x*x)@(x*x)))

    def predict(self, nominal_hz, nominal_pa: float, modulus_pa: float):
        f = np.asarray(nominal_hz, float)
        require(0 < nominal_pa < np.inf and 0 < modulus_pa < np.inf and
                f.ndim == 1 and f.size and np.isfinite(f).all() and min(f) > 0,
                'Invalid prediction spectrum')
        return f*np.sqrt(modulus_pa/nominal_pa)


class GridModes:
    """Map rectangular mode bases to a common normalized grid."""

    def __init__(self, alignment: ModalAlignment):
        self.alignment = alignment

    def align(self, reference, measured):
        old, new = np.asarray(reference), np.asarray(measured)
        require(old.ndim == new.ndim == 3 and old.shape[2] == new.shape[2]
                and min(*old.shape[:2], *new.shape[:2]) >= 2, 'Incompatible plate grids')
        axes = tuple(np.linspace(0, 1, n) for n in old.shape[:2])
        points = np.meshgrid(*(np.linspace(0, 1, n) for n in new.shape[:2]), indexing='ij')
        samples = RegularGridInterpolator(axes, old)(tuple(points))
        a = samples.reshape(-1, old.shape[2])
        b = new.reshape(a.shape)
        order, aligned = self.alignment.match(a, b, None)
        return order, aligned.reshape(new.shape), samples


class BarBendingConfig(AlignmentBindings, BarGeometryConfig):
    def get_thick_bar_class(self): return ThickBar
    def get_plate_scale_class(self): return PlateScale
    def get_grid_modes_class(self): return GridModes

    def configure(self):
        super().configure()
        self.register(ThickBar, self.get_thick_bar_class(), singleton=True)
        self.register(PlateScale, self.get_plate_scale_class(), singleton=True)
        self.register(GridModes, self.get_grid_modes_class(), singleton=True)
