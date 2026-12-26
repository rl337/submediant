"""Cross-check external impulse measurements before scoring local estimators."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from submediant.component_model import RATE, require
from submediant.dispersion_meter import DispersionMeter


def references():
    path = Path(__file__).resolve().parents[1]/'fixtures'/'filters'/'dispersion.json'
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == '5b100c5e48777e50d562f09108935f359dc66406c5bb8f59926c34326b4f8acf',
            'Changed diff-apf capture')
    for coefficient, echo, unmasked, phase, delay in json.loads(raw):
        yield (coefficient, echo, np.array(unmasked), np.asarray(phase, dtype=float),
               np.asarray(delay, dtype=float))


def validate(coefficient, echo, raw, phase, delay):
    w = 2*np.pi*np.arange(len(phase))/512
    z = np.exp(-1j*w)
    a = coefficient
    transfer = (z**7 if a is None else (a+z)/(1+a*z)) * (1+echo*z**16)
    lag = 7. if a is None else (1-a*a)/(1+a*a+2*a*np.cos(w))
    expected = (np.broadcast_to(lag, w.shape) + (8 if echo else 0))/RATE
    dw = 2*np.pi*RATE/512
    require(np.flatnonzero(np.isnan(phase)).tolist() == ([16, 48] if echo else []),
            'Incorrect notch mask')
    centers = np.isfinite(phase[:-2]+phase[1:-1]+phase[2:])
    require(np.array_equal(np.isfinite(delay), np.r_[False, centers, False]),
            'Difference crossed an unresolved bin')
    phase_error = np.nanmax(abs(np.angle(transfer*np.exp(-1j*phase))))
    lag_error = np.nanmax(abs(delay-expected))
    require(phase_error <= 1e-9 and lag_error <= 1e-6, 'Unqualified phase reference')
    raw_error = np.max(abs((raw[:-2]-raw[2:])/(2*dw)-expected[1:-1])) if echo else 0.
    return float(phase_error), float(lag_error), float(raw_error)


OBSERVATIONS = {
    'impulse_dispersion': ('cases', 'phase_error_rad', 'delay_error_s', 'magnitude_error',
                           'reference_rad', 'reference_s', 'unmasked_error_s',
                           'pure_range_s', 'dispersive_range_s'),
}


def difference(observed, reference):
    require(np.array_equal(np.isnan(observed), np.isnan(reference)), 'Changed phase or delay mask')
    return float(np.nanmax(abs(observed-reference)))


class DispersionActions:
    def __init__(self, meter: DispersionMeter):
        self.meter = meter

    def impulse_dispersion(self, *, relative_floor: float):
        impulse = np.eye(1, 512).ravel()
        errors, controls, adverse = [], [], []
        pure, dispersive = [], []
        magnitudes = {}
        for a, echo, raw, phase, delay in references():
            controls.append(validate(a, echo, raw, phase, delay))
            if echo:
                adverse.append(controls[-1][2])
            # Independent filter realizations, with identical echoes on each pair.
            response = np.roll(impulse, 7) if a is None else lfilter([a, 1.], [1., a], impulse)
            response[16:] += echo*response[:-16]
            reading = self.meter.measure(response, RATE, len(phase), relative_floor)
            target = magnitudes.setdefault(echo, reading.magnitude)
            errors.append((difference(reading.phase_rad, phase), difference(reading.delay_s, delay),
                           np.max(abs(reading.magnitude-target))))
            spread = np.nanmax(reading.delay_s)-np.nanmin(reading.delay_s)
            (pure if a is None else dispersive).append(spread)
        maximum = np.max(errors, axis=0)
        return dict(cases=len(errors), phase_error_rad=maximum[0], delay_error_s=maximum[1],
                    magnitude_error=maximum[2], reference_rad=max(c[0] for c in controls),
                    reference_s=max(c[1] for c in controls),
                    unmasked_error_s=min(adverse),
                    pure_range_s=max(pure), dispersive_range_s=min(dispersive))
