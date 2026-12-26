"""Compare a shared pickup bus to the closed form of continuous rotation."""
from itertools import product

import numpy as np

from submediant.tonewheel import TonewheelBank, WheelContact, WheelLayout


RATE = 24000
LAYOUT = WheelLayout(12, tuple(110 * 2**(i/12) for i in range(24)),
                     tuple(12 + (i+7) % 24 for i in range(24)))

OBSERVATIONS = {
    "wheel_routes": ("routes",),
    "wheel_overlap": ("matched_routes", "reset_microrad", "reset_microdb", "phase_rad",
                      "level_db", "improved", "signal_error"),
    "wheel_ripple": ("correlation", "absolute_correlation", "min_std_rad", "peak_error_rad"),
}


def _phase(slot, frames):
    return 2*np.pi * 110 * 2**((slot-12)/12) * frames / RATE


def _errors(signal, target):
    relative = signal / target
    return np.stack((abs(np.angle(relative[:, 0])), abs(20*np.log10(abs(relative[:, 1])))), axis=1)


class WheelActions:
    def __init__(self, bank: TonewheelBank):
        self.bank = bank

    def wheel_routes(self, *, keys: list, offsets: list):
        routes = (self.bank.route(LAYOUT, key+offset) for key, offset in product(keys, offsets))
        return dict(routes=" ".join(f"{wheel}/{side}" for wheel, side in routes))

    def wheel_overlap(self, *, keys: list, offset: int, carrier: int, donor: int,
                      gates: list, ages: list):
        first, second = keys
        frames = np.arange(max(gates)+513)
        slots = np.array([carrier, donor])
        reference = np.exp(1j*_phase(slots, frames[:, None])) * [1., .02]
        errors, resets, residuals = [], [], []
        matched = 0
        for gate in gates:
            contacts = (WheelContact(first+offset, 0, len(frames), 1.),
                        WheelContact(second+offset, gate, gate+512, .7))
            if all(self.bank.route(LAYOUT, c.request) == (carrier, donor) for c in contacts):
                matched += len(ages)
            signal = self.bank.mix(LAYOUT, contacts, len(frames), RATE, leakage=.02)
            target = reference * (1 + .7*((frames >= gate) & (frames < gate+512)))[:, None]
            residuals.append(abs(signal-target))
            indices = gate + np.asarray(ages)
            reset = reference[indices] + .7*reference[ages]
            resets.append(_errors(reset, target[indices]))
            errors.append(_errors(signal[indices], target[indices]))
        before, after = np.vstack(resets), np.vstack(errors)
        return dict(matched_routes=matched, reset_microrad=round(1e6*max(before[:, 0])),
                    reset_microdb=round(1e6*max(before[:, 1])), phase_rad=np.max(after[:, 0]),
                    level_db=np.max(after[:, 1]), improved=np.count_nonzero((after < before).all(axis=1)),
                    signal_error=np.max(residuals))

    def wheel_ripple(self, *, rates_hz: list):
        frames = np.arange(RATE)
        deviations, exact = [], []
        for slot, hz in zip((12, 35), rates_hz, strict=True):
            wave = self.bank.rotate(LAYOUT.frequencies_hz[slot-12], RATE, RATE,
                                    ripple_hz=hz, amplitude_rad=.015)
            deviations.append(np.unwrap(np.angle(wave)) - _phase(slot, frames))
            exact.append(.015*np.sin(2*np.pi*hz*frames/RATE))
        correlation = np.corrcoef(deviations)[0, 1]
        return dict(correlation=correlation, absolute_correlation=abs(correlation),
                    min_std_rad=np.min(np.std(deviations, axis=1)),
                    peak_error_rad=np.max(abs(np.subtract(deviations, exact))))
