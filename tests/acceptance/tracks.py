"""Compare duration-aware register changes with independent voice and impulse captures."""
from itertools import product

import numpy as np

from submediant.component_model import require
from submediant.register_tracks import GuideBreath, RegisterMeter, VentGuide, VentTransfer
from submediant.vent_response import RegisterResponse

from .vents import cylinder, dominant


OBSERVATIONS = {
    'sweep_return': ('resolved', 'modulus', 'phase', 'shift', 'unfiltered'),
    'measure_persistence': ('steady', 'decay', 'unsettled', 'quiet', 'frequency_error'),
    'check_pressure_sweep': ('cases', 'labels', 'sustained', 'decays', 'early_cents',
                             'late_cents', 'splits', 'original_pa', 'fresh_pa', 'misses_before',
                             'control_cents'),
}


def cents(x, y):
    return float(1200*abs(np.log2(x/y)))


class TracksActions:
    def __init__(self, transfer: VentTransfer, meter: RegisterMeter, voice: GuideBreath,
                 prior: RegisterResponse):
        self.transfer, self.meter, self.voice, self.prior = transfer, meter, voice, prior

    def sweep_return(self, *, bell: list, bins: list, references: list, vents: list, values: list):
        grid = np.asarray(bins)*48000/65536
        errors, angles, adverse, rows = [], [], [], []
        for (ref, opening), row in zip(product(references, vents), values, strict=True):
            guide = VentGuide(cylinder(), 48000, opening, *bell, dispersion_hz=ref)
            target = np.asarray(row) @ [1, 1j]
            result = self.transfer.response(guide, grid)[0]
            require(result.shape == target.shape == grid.shape and np.all(abs(target) > 1e-4)
                    and np.all(abs(result) > 1e-4), 'Unresolved reflection')
            flat = self.transfer.response(guide, grid, disperse=False)[0]
            errors.extend(abs(abs(result)-abs(target)))
            angles.extend(abs(np.angle(result/target)))
            adverse.extend(abs(flat-target))
            rows.append(result)
        low, high = np.split(np.array(rows), 2)
        return dict(resolved=len(errors), modulus=float(max(errors)), phase=float(max(angles)),
                    shift=float(np.max(abs(np.angle(low/high)))), unfiltered=float(max(adverse)))

    def measure_persistence(self, *, tone_hz: float):
        t = np.arange(48000)/48000
        wave = np.cos(t*2*np.pi*tone_hz)
        envelopes = [1., np.exp(-4*t), np.exp(4*t), np.where(t < .5, 1., .001)]
        steady, falling, rising, quiet = [
            self.meter.read(wave*env, 48000, 12000) for env in envelopes]
        return dict(steady=steady.state == 'sustained', decay=falling.state == 'decay',
                    unsettled=rising.state == 'unsettled', quiet=quiet.state == 'decay',
                    frequency_error=abs(steady.last_hz-tone_hz))

    def check_pressure_sweep(self, *, bell: list, rows: list):
        early, late, baseline = [], [], []
        labels = decays = splits = misses = 0
        crossings = [[], []]
        for i, (key, host, before) in enumerate(rows):
            pressure, lip, opening = key
            guide = VentGuide(cylinder(), 48000, opening, *bell)
            control = self.prior.blow(guide.pipe, pressure, lip, opening, 48000)
            previous = dominant(control[:16384])
            previous_state = self.meter.read(control, 48000, 12000)
            require(previous_state.state == before[1], 'Changed baseline classification')
            baseline.append(cents(previous, before[0]))
            signal = self.voice.blow(guide, pressure, lip, 48000)
            peak = dominant(signal[:16384])
            measured = self.meter.read(signal, 48000, 12000)
            early.append(cents(peak, host[0]))
            labels += measured.state == host[1]
            if host[1] == 'sustained':
                late.append(cents(measured.last_hz, host[2]))
            if lip == 40:
                decays += measured.state == 'decay'
                splits += int((peak >= 60) != (host[0] >= 60))
                misses += int((previous >= 60) != (host[0] >= 60))
                if peak >= 60:
                    crossings[int(i >= 15)].append(pressure)
        return dict(cases=len(rows), labels=labels, sustained=len(late), decays=decays,
                    early_cents=max(early), late_cents=max(late), splits=splits,
                    original_pa=min(crossings[0], default=0.), fresh_pa=min(crossings[1], default=0.),
                    misses_before=misses, control_cents=max(baseline))
