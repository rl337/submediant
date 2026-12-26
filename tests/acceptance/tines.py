"""Pajupilli motion and pickup observations and independent feedback controls."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from submediant.component_model import require
from submediant.tine_response import Coil, FeedbackDelay, MagneticPickup, StrikeCurve, TineBank


OBSERVATIONS = {
    'disconnect_bar': ('cases', 'axis_difference', 'beat_change_db', 'decay_change_db', 'error_db'),
    'fit_pickup': ('keys', 'relative_error', 'held_db', 'linear_db'),
    'hold_strikes': ('held', 'anchor_db', 'linear_db', 'calibrated_db'),
    'tune_feedback': ('cases', 'delay_error', 'loss_error', 'baseline_cents', 'corrected_cents'),
}


def capture():
    data = (Path(__file__).resolve().parents[1]/'fixtures/tines/control.json').read_bytes()
    require(sha256(data).hexdigest() == '2c3b2b9397c91c23e6a6b5db2e190edb75234630b4dadc478960ce4a0b07b571',
            'Changed tine observations')
    return json.loads(data)


def measure_pass(rate, hz, delay, pole):
    # Settle the actual sampled stages. Use the integer-delayed carrier as phase reference.
    ticks = np.arange(rate//100)
    omega = 2*np.pi*hz/rate
    carrier = np.exp(1j*omega*ticks)
    n = int(delay)
    ref = carrier[1:len(ticks)-n]
    tap = ref*(1-delay+n)+carrier[:len(ref)]*(delay-n)
    filtered = lfilter([1-pole], [1, -pole], tap)
    stages = np.mean(np.array([tap/ref, filtered/tap])[:, -100:], axis=1)
    return [n, 0]-np.angle(stages)/omega, 20*np.log10(abs(stages))


GEOMETRIES = [(1., .2), (1.4, .4)]


class TinesActions:
    def __init__(self, bank: TineBank, pickup: MagneticPickup, strikes: StrikeCurve,
                 feedback: FeedbackDelay):
        self.bank, self.pickup, self.strikes, self.feedback = bank, pickup, strikes, feedback

    def disconnect_bar(self, *, notes: list):
        target = capture()
        require(notes == [220, 440], 'Changed tine frequencies')
        residual, changes, errors = [], [], []
        for i, hz in enumerate(notes):
            observations = []
            for j, drive in enumerate((0., 12.)):
                x, y, bar = self.bank.ring(24000, 48000, [hz, hz+2, hz-3], [1., 1.3, 3.], .24, drive)
                if not j:
                    axes = np.array([x, y])
                residual.append(np.max(abs(axes-[x, y])))
                power = (x+y+bar)**2
                depth = np.ptp(10*np.log10(power[:12000].reshape(10, -1).mean(axis=1)))
                loss = 10*np.log10(power[:12000].sum()/power[-12000:].sum())
                observations.append(np.array([depth, loss]))
                errors.extend([abs(target['depth'][i][j]-depth), abs(target['loss'][i][j]-loss)])
            changes.append(abs(observations[1]-observations[0]))
        beat, decay = np.min(changes, axis=0)
        return dict(cases=len(notes), axis_difference=float(max(residual)), beat_change_db=float(beat),
                    decay_change_db=float(decay), error_db=float(max(errors)))

    def fit_pickup(self, *, excursions: list):
        require(excursions == [.8, .3, .5], 'Changed pickup amplitudes')
        geometry, held, linear = [], [], []
        for pair, row in zip(GEOMETRIES, np.array(capture()['levels']), strict=True):
            fit = self.pickup.estimate(excursions[:2], row[:2], Coil(1.2, .3))
            geometry.extend(abs(np.array([fit.gap_mm, fit.offset_mm])/pair-1))
            held.extend(abs(self.pickup.levels(fit, excursions[2:], 5)[0]-row[2]))
            # A linear velocity sensor has no H2–5 at any gain on this pure motion.
            linear.append(max(abs(row[2, 1:]+120.)))
        return dict(keys=len(linear), relative_error=float(max(geometry)),
                    held_db=float(max(held)), linear_db=float(min(linear)))

    def hold_strikes(self, *, strengths: list, exponent: float):
        require(strengths == [.6, .25, 1.], 'Changed strike split')
        anchor, linear, calibrated = [], [], []
        for pair, row in zip(GEOMETRIES, np.array(capture()['levels']), strict=True):
            target = row[3:, 0]
            for power, errors in ((1., linear), (exponent, calibrated)):
                motion = self.strikes.excursions(strengths, 1., power)
                levels = self.pickup.levels(Coil(*pair), motion, 1)[:, 0]
                trim = target[0]-levels[0]
                residual = abs(levels+trim-target)
                anchor.append(residual[0])
                errors.extend(residual[1:])
        return dict(held=len(linear), anchor_db=float(max(anchor)), linear_db=float(min(linear)),
                    calibrated_db=float(max(calibrated)))

    def tune_feedback(self, *, rates: list, periods: list, pole: float):
        timing, losses, old, corrected = [], [], [], []
        for rate in rates:
            for period in periods:
                hz = rate/period
                for p in (0., pole):
                    tuned = self.feedback.tune(rate, hz, p)
                    for corrected_run, delay in enumerate((period, tuned)):
                        stages = self.feedback.stages(rate, hz, delay, p)
                        samples, db = measure_pass(rate, hz, delay, p)
                        timing.extend(abs(samples-[s.delay_samples for s in stages]))
                        losses.extend(abs(db-[s.level_db for s in stages]))
                        cents = abs(1200*np.log2(samples.sum()/period))
                        if corrected_run:
                            corrected.append(cents)
                        elif p:
                            old.append(cents)
        return dict(cases=len(timing)//4, delay_error=float(max(timing)), loss_error=float(max(losses)),
                    baseline_cents=float(min(old)), corrected_cents=float(max(corrected)))
