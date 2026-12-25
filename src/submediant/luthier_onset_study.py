"""WIND02. Local small-signal stability targets and pressure-window controls."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from .component_model import require
from .luthier_bore_study import Cylinder


BORE = Cylinder(.43, .008)
HZ = 344 / (4 * BORE.length_m)
OMEGA = 2 * math.pi * HZ
LIP = 2 * math.pi * 160
RATES = (24000, 48000)
SEEDS = (1e-5, 1e-4)
FLOOR = .001
PROTOCOL = dict(
    id='WIND02-v1', reference='Local characteristic roots and labeled synthetic pressure windows',
    hypothesis='Pressure trajectories recover both stability crossings. Shorter lags resolve false locks.',
    bore=asdict(BORE), bore_hz=HZ, loss_per_s=40, lip_hz=160, lip_damping_ratio=.12,
    scale_pa=3000, sample_rates_hz=list(RATES), seeds_pa=list(SEEDS), gate_rms_pa=FLOOR,
    relative_pressures=[i/20 for i in range(2, 19)], duration_ms=160, fit_start_ms=100,
    window_ms=40, correlation_gate=.96, max_growth_error_per_s=.02, max_crossing_error_pa=2.,
    max_halving_change_pa=.2, rule='All growth signs, tolerances, reference labels and recoveries. '
    'Fewer wrong locks missed per rate, no false alarms. Keep all quiet windows and missed attacks.')


@dataclass(frozen=True)
class OperatingPoint:
    player: str
    pressure_fraction: float

    def growth(self):
        """Largest real part of the independent characteristic polynomial."""
        b = self.pressure_fraction
        if self.player == 'reed':
            return 30 * (3*b-1) / math.sqrt(b) - 20
        require(self.player == 'lip', 'Unknown pressure driver')
        # (s² + 40s + w²)(s² + 2ζLs + L²) + 100 b L² s = 0
        coefficients = np.polymul([1, 40, OMEGA**2], [1, .24*LIP, LIP**2])
        coefficients[-2] += 100*b*LIP**2
        return float(np.max(np.roots(coefficients).real))


def correlation(x, lag):
    a, b = x[:-lag], x[lag:]
    norm = math.sqrt(float((a @ a)*(b @ b)))
    return float(a @ b)/norm if norm else 0.


def period_only(x, period):
    if np.mean(x*x) < FLOOR**2:
        return 'quiet'
    return 'intended' if correlation(x, period) >= .96 else 'unstable'


def fixtures(rate):
    """Disjoint 40 ms windows. Last two windows of each recovery are valid."""
    t = np.arange(rate//25) / rate
    phase = 2*np.pi*HZ*t
    fundamental = np.sin(phase)
    waves = dict(intended=fundamental, octave=np.sin(2*phase), twelfth=np.sin(3*phase),
                 quiet=np.zeros_like(t), unstable=np.sin(phase*(1+12*t)),
                 rich=fundamental+3*np.sin(2*phase))
    for name, x in waves.items():
        yield name, [x]*3, ['intended' if name == 'rich' else name]*3
    for label in ('octave', 'twelfth'):
        yield label+'-start', [waves[label], fundamental, fundamental], [label, 'intended', 'intended']


def peak_fit(trace, rate):
    """Fit logarithmic growth to parabolically interpolated pressure maxima."""
    x = trace[rate//10:]
    i = np.flatnonzero((x[1:-1] >= x[:-2]) & (x[1:-1] > x[2:])) + 1
    require(len(i) >= 6, 'Insufficient pressure peaks')
    a, b, c = x[i-1], x[i], x[i+1]
    shift = .5*(a-c)/(a-2*b+c)
    peaks = b + .25*(c-a)*shift
    require(np.all(peaks > 0), 'Invalid maxima')
    return float(np.polyfit((i+shift)/rate, np.log(peaks), 1)[0])


class OnsetMeasurement:
    def baseline(self):
        targets = []
        for player in ('reed', 'lip'):
            def growth(b):
                return OperatingPoint(player, b).growth()
            crossing = brentq(growth, .1, .9, xtol=1e-13)
            targets.append(dict(player=player, crossing_pa=3000*crossing,
                                growth_per_s=[growth(b) for b in PROTOCOL['relative_pressures']]))
        controls = []
        for rate in RATES:
            for name, windows, labels in fixtures(rate):
                observed = [period_only(x, round(rate/HZ)) for x in windows]
                controls.append(dict(rate=rate, name=name, target=labels, period_only=observed))
        return dict(protocol=PROTOCOL, targets=targets, controls=controls,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
