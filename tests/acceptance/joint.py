"""Measure synchronized pressure and turbulence before any held onset is supplied."""
from dataclasses import dataclass
from itertools import product
from math import atan2, cos, hypot, sin

import numpy as np

from submediant.component_model import require
from submediant.wind_feedback import FeedbackCorrection, FeedbackReading
from submediant.wind_forecast import JetCorrection
from submediant.wind_turbulence import JetSignature

from .captures import capture
from .forecast import ForecastActions, Take, rotate, summarize
from .junction import JunctionActions, compare_band, windows
from .phase import _score
from .phase_capture import PhaseCapture


BASE_CLOCKS = ('output', 'matched', 'previous', 'unchanged', 'incumbent', 'modal')


@dataclass(frozen=True)
class Attack:
    take: Take
    reading: FeedbackReading
    incoming: FeedbackReading | None = None


def validate_reading(reading, jet, pressure, balance):
    velocity_error, jet_growth = compare_band(reading.jet_m_s, jet)
    pressure_error, pressure_growth = compare_band(reading.pressure_pa, pressure)
    require(min(hypot(*jet[:2]), hypot(*pressure[:2])) > 1e-12
            and reading.pressure_lead_rad is not None and reading.pressure_pa.growth is not None
            and reading.jet_m_s.growth is not None, 'Unresolved joint prefix')
    delta = reading.pressure_lead_rad - (atan2(-pressure[1], pressure[0])-atan2(-jet[1], jet[0]))
    return velocity_error, pressure_error, balance, max(jet_growth, pressure_growth), abs(atan2(sin(delta), cos(delta)))


class JointActions:
    def __init__(self, history: PhaseCapture, clocks: ForecastActions, junction: JunctionActions,
                 signature: JetSignature, correction: JetCorrection, predictor: FeedbackCorrection):
        self.predictor = predictor
        self.history, self.clocks, self.junction = history, clocks, junction
        self.signature, self.correction = signature, correction

    def observations(self, aim_um, directional=False):
        old = {(r.take.seed, r.take.ramp_ms): r for r in self.history.observations(aim_um)}
        fresh = {}
        grids = [('re25', 1501, 18.75, 5), ('re26', 1601, 16.25, 6)]
        if directional:
            grids = [('re29', 1701, 18.875, 5), ('re30', 1801, 16.375, 6)]
        for name, first, start, count in grids:
            seeds = range(first, first+64)
            ramps = [start+8*i for i in range(count)]
            require(all(s not in seeds and t not in ramps for s, t in (*old, *fresh)), 'Reused input')
            fresh.update(dict.fromkeys(product(seeds, ramps), name))
        measurements, errors = [], []
        raw = capture('re29-re30' if directional else 're25-re26')
        require(len(raw) == 4938, 'Incomplete joint capture')
        for aim, seed, ramp, jet, bore, velocity, pressure, balance, *scans in raw:
            if aim != aim_um:
                continue
            key = seed, ramp
            require(key in old or key in fresh, 'Unexpected attack')
            values = np.asarray(jet)
            require(values.shape == np.shape(bore) == (6, 4) and np.isfinite([jet, bore]).all(),
                    'Invalid window moments')
            signature = self.signature.features(values[:, :2], 48)
            reading = self.junction.read(windows(np.asarray(bore)[:, [2, 3, 1]]),
                                         windows(values[:, [2, 3, 1]]))
            errors.append(validate_reading(reading, velocity, pressure, balance))
            incoming = None
            if directional:
                moments, reference, *scans = scans
                require(np.shape(moments) == (6, 4) and np.isfinite(moments).all(),
                        'Invalid face measurements')
                incoming = self.junction.read(windows(np.asarray(moments)[:, [2, 3, 1]]),
                                              windows(values[:, [2, 3, 1]]))
                errors.append(validate_reading(incoming, velocity, reference, 0.))
            if key in old:
                previous = old.pop(key)
                take = previous.take
                require(not scans and np.array_equal(signature, take.signature)
                        and np.max(abs(previous.mode-velocity[:3])) <= 1e-10, 'Changed historical jet')
            else:
                target, margin = self.history._dry(scans)
                take = Take(fresh.pop(key), seed, ramp, margin, signature, np.asarray(velocity[:2]), target)
            measurements.append(Attack(take, reading, incoming))
        require(not old and not fresh, 'Missing pressure observations')
        measurements.sort(key=lambda r: (r.take.grid, r.take.ramp_ms, r.take.seed))
        takes = [a.take for a in measurements]
        peaks = np.max(errors, axis=0)
        require(np.all(peaks <= [1e-10]*3+[1e-8]*2), 'Unqualified prefix measurements')
        jets = np.array([[a.reading.jet_m_s.phasor.real, -a.reading.jet_m_s.phasor.imag]
                         for a in measurements])
        swapped = np.min(np.max(abs(jets[rotate(takes)]-np.array([t.wet for t in takes])), axis=1))
        margin = min(t.margin for t in takes)
        require(swapped > 1e-6 and margin > 0, 'Unresolved rotation or late prefix')
        metrics = dict(jet_error=peaks[0], pressure_error=peaks[1], balance_error=peaks[2],
                       growth_error=peaks[3], phase_error=peaks[4], swapped_error=swapped,
                       margin_frames=margin, pairs=len(takes))
        return measurements, metrics

    def baseline(self, aim_um, training, pool, fresh, signed):
        rows, metrics = self.observations(aim_um, fresh in ("re29", "re30"))
        train = [r for r in rows if r.take.grid in training]
        held = [r for r in rows if r.take.grid in pool or r.take.grid == fresh]
        require({r.take.grid for r in train} == set(training)
                and {r.take.grid for r in held} == {*pool, fresh} and fresh not in pool,
                'Incomplete forecast groups')
        for attr in ('seed', 'ramp_ms'):
            require({getattr(r.take, attr) for r in train}.isdisjoint(
                getattr(r.take, attr) for r in held), 'Training leakage')
        split = len(train)
        metrics['training'] = split
        takes = [r.take for r in train+held]
        ramps = np.array([t.ramp_ms for t in takes])
        target = np.array([t.target for t in takes])
        base, predictions = self.clocks.controls(aim_um, ramps, takes[:split], target[:split], not signed)
        residual = target[:split]-base[:split]
        modes = [r.reading.jet_m_s for r in train+held]
        modal = np.array([[b.phasor.real, -b.phasor.imag, b.rms] for b in modes])
        for name, signals in [('incumbent', np.array([t.signature for t in takes])), ('modal', modal)]:
            fit = self.correction.fit(ramps[:split].copy(), signals[:split].copy(), residual.copy(),
                                      signed=signed, penalty=float(signed), modal=name == 'modal')
            change = self.correction.predict(fit, ramps[split:].copy(), signals[split:].copy())
            require(change.shape == base[split:].shape, 'Missing historical prediction')
            predictions[name] = base[split:]+change
        groups = {'fresh': [i for i, r in enumerate(held) if r.take.grid == fresh]}
        if pool:
            groups['pool'] = np.arange(len(held))
        for name, indices in groups.items():
            metrics.update(summarize('base_'+name, predictions, target[split:], indices, BASE_CLOCKS))
        if train[0].incoming is not None:
            fit = self.predictor.fit(ramps[:split].copy(), [r.reading for r in train],
                                     residual.copy(), phase=signed, penalty=float(signed))
            change = self.predictor.predict(fit, ramps[split:].copy(), [r.reading for r in held])
            predictions['net'] = predictions['unchanged']+change
            for name, indices in groups.items():
                metrics.update(summarize('net_'+name, predictions, target[split:], indices, ('net',)))
        return metrics, predictions, groups, train, held, residual, target[split:]

    def forecast_feedback(self, *, aim_um: int, training: list, pool: list, fresh: str, signed: bool):
        metrics, predictions, groups, train, held, residual, target = self.baseline(
            aim_um, training, pool, fresh, signed)
        def feature(row):
            return row.incoming if row.incoming is not None else row.reading

        fit = self.predictor.fit(np.array([r.take.ramp_ms for r in train]),
                                 [feature(r) for r in train], residual,
                                 phase=signed, penalty=float(signed))
        ramps = np.array([r.take.ramp_ms for r in held])
        shuffled = rotate([r.take for r in held])
        for name, order in [('candidate', range(len(held))), ('shuffled', shuffled)]:
            change = self.predictor.predict(fit, ramps.copy(), [feature(held[i]) for i in order])
            require(change.shape == target.shape, 'Incomplete feedback forecast')
            predictions[name] = predictions['unchanged'] + change
        for sample, indices in groups.items():
            metrics.update(_score(sample, predictions, target, indices, not signed))
            if 'net' in predictions:
                def median_error(key):
                    return np.median(abs(predictions[key]-target)[indices, 1])
                metrics[sample+'_beats_net'] = bool(median_error('candidate') < median_error('net'))
        return metrics


OBSERVATIONS = {
    'forecast_feedback': ('jet_error', 'pressure_error', 'balance_error', 'growth_error',
                          'phase_error', 'swapped_error', 'margin_frames', 'pairs', 'training',
                          'fresh_failures', 'pool_failures', 'fresh_beats_net', 'pool_beats_net',
                          *(sample+'_'+metric for sample in ('base_fresh', 'base_pool', 'fresh', 'pool',
                                                                   'net_fresh', 'net_pool')
                            for metric in ('rows', 'primary', 'secondary', 'residual_digest'))),
}
