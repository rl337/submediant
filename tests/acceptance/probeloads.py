"""Known pressure ratios and independent complex loads at a fixed plane."""
from cmath import exp
from math import tau

from submediant.bore_geometry import ExponentialBore
from submediant.wind_acoustics import Cylinder


def readings(horn: ExponentialBore, slope: float):
    tube = Cylinder(.43, .002)
    scale = horn.bore.characteristic(tube)
    for hz in (250, 710, 1490, 2730, 3980):
        k = tau*hz/344

        def ratio(z):
            reflection = (z-1)/(z+1)
            def pressure(x):
                return exp(1j*k*x)+reflection*exp(-1j*k*x)
            return 1.13*exp(.21j)*pressure(.013)/pressure(.043)

        inlet = horn.impedance(tube, slope, k)/scale
        loads = (.25, 1., 4., 1.6+.3j, inlet, inlet+.08)
        yield hz, scale, loads, tuple(map(ratio, loads))
