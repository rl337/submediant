"""Known pressure ratios and independent complex loads at a fixed plane."""
from cmath import exp
from math import tau

from submediant.bore_geometry import ExponentialBore, ProbeCalibration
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


OBSERVATIONS = {'probe_loads': ('cases', 'error', 'increment', 'improvement', 'gain_misses')}


class ProbeloadsActions:
    def __init__(self, horn: ExponentialBore, calibration: ProbeCalibration):
        self.horn, self.calibration = horn, calibration

    def probe_loads(self, slope: float):
        errors, baseline, series = [], [], []
        misses = 0
        for _, scale, z, ratios in readings(self.horn, slope):
            plane = self.calibration.fit(ratios[:3], [v*scale for v in z[:3]])
            measured = [plane.impedance(x)/scale for x in ratios[3:]]
            errors.extend(abs(x-y) for x, y in zip(measured, z[3:], strict=True))
            baseline.extend(abs(x/ratios[1]-y) for x, y in zip(ratios[3:], z[3:], strict=True))
            series.append(abs(measured[2]-measured[1]-.08))
            misses += abs(plane.impedance(ratios[3]*1.01)/scale-z[3]) <= 1e-6
        return dict(cases=len(errors), error=max(errors), increment=max(series),
                    improvement=max(baseline)-max(errors), gain_misses=misses)
